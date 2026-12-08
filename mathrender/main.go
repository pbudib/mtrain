// mtrain-math renders LaTeX through latex and dvipng. The helper owns only
// terminal-cell sizing and placement; TeX owns parsing, fonts and typesetting.
// Protocol: one JSON request per line on stdin, one JSON response per line on
// stdout. Diagnostics from the external programs never reach the terminal.
package main

import (
	"bufio"
	"bytes"
	"context"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"image"
	"image/draw"
	"image/png"
	"math"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"time"
)

const version = "3"

type request struct {
	Tex         string  `json:"tex"`
	Display     bool    `json:"display"`
	AutoDisplay bool    `json:"auto_display"`
	CellW       int     `json:"cw"`
	CellH       int     `json:"ch"`
	Em          float64 `json:"em"`
	Color       string  `json:"color"`
	MaxCols     int     `json:"max_cols"`
	Baseline    float64 `json:"baseline"`
}

type response struct {
	NeedsDisplay bool   `json:"needs_display,omitempty"`
	OK           bool   `json:"ok"`
	Error        string `json:"error,omitempty"`
	Cols         int    `json:"cols,omitempty"`
	Rows         int    `json:"rows,omitempty"`
	PNG          string `json:"png,omitempty"`
}

var (
	encoder       = png.Encoder{CompressionLevel: png.BestSpeed}
	heightPattern = regexp.MustCompile(`height=(-?\d+)`)
	colorPattern  = regexp.MustCompile(`^#[0-9a-fA-F]{6}$`)
	displayEnv    = regexp.MustCompile(`^\s*\\begin\{(align\*?|alignat\*?|gather\*?|multline\*?|equation\*?|eqnarray\*?)\}`)
)

func document(req request) string {
	body := "$"
	if req.Display {
		body += `\displaystyle `
	}
	body += req.Tex + "\n$" // A trailing TeX comment must not swallow our closing delimiter.
	if displayEnv.MatchString(req.Tex) {
		body = req.Tex
	}
	return `\documentclass[10pt]{article}
\usepackage[T1]{fontenc}
\usepackage{amsmath,amssymb}
\usepackage[active,tightpage]{preview}
\setlength\PreviewBorder{0pt}
\pagestyle{empty}
\begin{document}
\begin{preview}
` + body + "\n\\end{preview}\n\\end{document}\n"
}

// Each request has a shared deadline shorter than the Python client's timeout.
// TeX runs in a scratch directory with shell escape disabled and kpathsea's
// restrictive file access settings. No packages are fetched at runtime.
func run(ctx context.Context, dir, name string, args ...string) ([]byte, error) {
	cmd := exec.CommandContext(ctx, name, args...)
	cmd.Dir = dir
	cmd.Env = append(os.Environ(), "openin_any=p", "openout_any=p", "shell_escape=f")
	out, err := cmd.CombinedOutput()
	if ctx.Err() != nil {
		return nil, fmt.Errorf("%s timed out", name)
	}
	if err != nil {
		for _, line := range strings.Split(string(out), "\n") {
			if strings.HasPrefix(line, "!") {
				return nil, fmt.Errorf("%s: %s", name, line)
			}
		}
		return nil, fmt.Errorf("%s: %w", name, err)
	}
	return out, nil
}

func rasterize(ctx context.Context, dir string, dpi float64, color string) (image.Image, int, error) {
	if !colorPattern.MatchString(color) {
		color = "#ffffff"
	}
	rgb, _ := strconv.ParseUint(color[1:], 16, 32)
	fg := fmt.Sprintf("rgb %.6f %.6f %.6f", float64(rgb>>16)/255, float64((rgb>>8)&255)/255, float64(rgb&255)/255)
	out, err := run(ctx, dir, "dvipng", "-T", "tight", "-bg", "Transparent", "-fg", fg,
		"--height", "--depth", "--strict", "--nogs", "--norawps", "-D", fmt.Sprintf("%.6f", dpi),
		"-o", "formula.png", "formula.dvi")
	if err != nil {
		return nil, 0, err
	}
	match := heightPattern.FindSubmatch(out)
	if match == nil {
		return nil, 0, fmt.Errorf("dvipng did not report a baseline")
	}
	height, _ := strconv.Atoi(string(match[1]))
	f, err := os.Open(filepath.Join(dir, "formula.png"))
	if err != nil {
		return nil, 0, err
	}
	defer f.Close()
	config, err := png.DecodeConfig(f)
	if err != nil {
		return nil, 0, err
	}
	if config.Width <= 0 || config.Height <= 0 || int64(config.Width)*int64(config.Height) > 16_000_000 {
		return nil, 0, fmt.Errorf("formula exceeds rendering limits")
	}
	if _, err := f.Seek(0, 0); err != nil {
		return nil, 0, err
	}
	img, err := png.Decode(f)
	if err != nil {
		return nil, 0, err
	}
	// Display environments can include a full text-width box. Trim transparent
	// margins before fitting, while keeping the baseline relative to the ink.
	ink := image.Rectangle{}
	for y := 0; y < config.Height; y++ {
		for x := 0; x < config.Width; x++ {
			if _, _, _, alpha := img.At(x, y).RGBA(); alpha != 0 {
				ink = ink.Union(image.Rect(x, y, x+1, y+1))
			}
		}
	}
	if ink.Empty() {
		return nil, 0, fmt.Errorf("nothing to draw")
	}
	cropped := image.NewNRGBA(image.Rect(0, 0, ink.Dx(), ink.Dy()))
	draw.Draw(cropped, cropped.Bounds(), img, ink.Min, draw.Src)
	return cropped, height - ink.Min.Y, nil
}

func render(req request) response {
	resp, err := renderFormula(req)
	if err != nil {
		return response{Error: err.Error()}
	}
	return resp
}

func renderFormula(req request) (response, error) {
	if req.CellW <= 0 || req.CellH <= 0 || req.Em <= 0 || req.CellW > 512 || req.CellH > 1024 || req.Em > 1024 {
		return response{}, fmt.Errorf("cw, ch and em must be positive and within rendering limits")
	}
	if req.MaxCols < 0 || req.MaxCols > 4096 {
		return response{}, fmt.Errorf("max_cols must be between 0 and 4096")
	}
	if strings.TrimSpace(req.Tex) == "" {
		return response{}, fmt.Errorf("empty formula")
	}
	dir, err := os.MkdirTemp("", "mtrain-math-*")
	if err != nil {
		return response{}, err
	}
	defer os.RemoveAll(dir)
	if err := os.WriteFile(filepath.Join(dir, "formula.tex"), []byte(document(req)), 0600); err != nil {
		return response{}, err
	}
	ctx, cancel := context.WithTimeout(context.Background(), 8*time.Second)
	defer cancel()
	if _, err := run(ctx, dir, "latex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "formula.tex"); err != nil {
		return response{}, err
	}
	dpi := req.Em * 72.27 / 10 // TeX points per inch, using a 10pt document.
	img, ascent, err := rasterize(ctx, dir, dpi, req.Color)
	if err != nil {
		return response{}, err
	}
	w, h := img.Bounds().Dx(), img.Bounds().Dy()
	cw, ch := float64(req.CellW), float64(req.CellH)
	base := req.Baseline
	if base <= 0 || base >= 1 {
		base = 0.78
	}
	baseline := int(math.Round(ch * base))
	fit, anchored := 1.0, !req.Display
	if !req.Display {
		if ascent > baseline {
			fit = math.Min(fit, float64(baseline)/float64(ascent))
		}
		if descent := h - ascent; descent > req.CellH-baseline {
			fit = math.Min(fit, float64(req.CellH-baseline)/float64(descent))
		}
		if fit < 0.8 {
			fit = math.Min(1, ch/float64(h))
			anchored = false
		}
		if req.AutoDisplay && fit < 0.70 {
			return response{NeedsDisplay: true}, nil
		}
	}
	side := 0
	if !req.Display {
		side = int(math.Ceil(cw / 6))
	}
	if req.MaxCols > 0 {
		fit = math.Min(fit, float64(max(1, req.MaxCols*req.CellW-2*side))/float64(w))
	}
	// Render at the final resolution instead of resampling an antialiased image.
	// Pixel rounding may need a correction to stay inside the cell grid.
	for attempt := 0; fit < 1 && attempt < 4; attempt++ {
		dpi *= fit
		img, ascent, err = rasterize(ctx, dir, dpi, req.Color)
		if err != nil {
			return response{}, err
		}
		w, h = img.Bounds().Dx(), img.Bounds().Dy()
		fit = 1
		if req.MaxCols > 0 && w+2*side > req.MaxCols*req.CellW {
			fit = math.Min(fit, float64(max(1, req.MaxCols*req.CellW-2*side-1))/float64(w))
		}
		if !req.Display && h > req.CellH {
			fit = math.Min(fit, float64(req.CellH-1)/float64(h))
		}
	}
	cols := max(1, int(math.Ceil(float64(w+2*side)/cw)))
	rows, x, y := 1, (cols*req.CellW-w)/2, baseline-ascent
	if req.Display {
		rows = max(1, int(math.Ceil((float64(h)+0.5*ch)/ch)))
		x, y = 0, (rows*req.CellH-h)/2
	} else if !anchored || y < 0 || y+h > req.CellH {
		y = (req.CellH - h) / 2
	}
	if (req.MaxCols > 0 && cols > req.MaxCols) || h > rows*req.CellH || cols*req.CellW*rows*req.CellH > 16_000_000 {
		return response{}, fmt.Errorf("formula exceeds rendering limits")
	}
	canvas := image.NewNRGBA(image.Rect(0, 0, cols*req.CellW, rows*req.CellH))
	draw.Draw(canvas, image.Rect(x, y, x+w, y+h), img, img.Bounds().Min, draw.Src)
	var buf bytes.Buffer
	if err := encoder.Encode(&buf, canvas); err != nil {
		return response{}, err
	}
	return response{OK: true, Cols: cols, Rows: rows, PNG: base64.StdEncoding.EncodeToString(buf.Bytes())}, nil
}

func main() {
	if len(os.Args) > 1 {
		switch os.Args[1] {
		case "--version", "-v":
			fmt.Printf("mtrain-math %s (latex + dvipng)\n", version)
			return
		case "--check":
			resp := render(request{Tex: "x^2", CellW: 10, CellH: 20, Em: 20})
			if !resp.OK {
				fmt.Fprintln(os.Stderr, resp.Error)
				os.Exit(1)
			}
			fmt.Println("latex + dvipng ready")
			return
		default:
			fmt.Fprintln(os.Stderr, "usage: mtrain-math [--version | --check] (JSON lines on stdin/stdout)")
			os.Exit(2)
		}
	}
	in := bufio.NewScanner(os.Stdin)
	in.Buffer(make([]byte, 0, 1<<20), 1<<24)
	out := bufio.NewWriter(os.Stdout)
	enc := json.NewEncoder(out)
	for in.Scan() {
		line := bytes.TrimSpace(in.Bytes())
		if len(line) == 0 {
			continue
		}
		var req request
		var resp response
		if err := json.Unmarshal(line, &req); err != nil {
			resp = response{Error: "bad request: " + err.Error()}
		} else {
			resp = render(req)
		}
		enc.Encode(resp)
		out.Flush()
	}
}
