// mtrain-math-termtex typesets LaTeX formulas into PNG images sized for a terminal's
// cell grid. It is a thin layer over termtex (github.com/junosuarez/termtex),
// used as a library, and exists so that mtrain can
//
//   - render every formula of a problem in one process,
//   - get images that are an exact number of cells wide and tall, so the
//     terminal never resamples them, and
//   - put the baseline of inline math on the baseline of the text row.
//
// Protocol: one JSON request per line on stdin, one JSON response per line on
// stdout, in the same order. The helper never writes to the terminal itself.
package main

import (
	"bufio"
	"bytes"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"image"
	"image/png"
	"math"
	"os"

	"github.com/junosuarez/termtex/pkg/raster"
	"github.com/junosuarez/termtex/pkg/tex"
)

const version = "2"

// layoutSize is the font size formulas are laid out at. termtex measures a
// page in units of FontSize*1.23, so one em is layoutEm units; the raster
// scale then decides how many device pixels that becomes.
const (
	layoutSize = 32.0
	layoutEm   = layoutSize * 1.23
)

type request struct {
	Tex         string  `json:"tex"`
	Display     bool    `json:"display"`
	AutoDisplay bool    `json:"auto_display"` // caller can lay out a tall inline formula separately
	CellW       int     `json:"cw"`           // cell width in device pixels
	CellH       int     `json:"ch"`           // cell height in device pixels
	Em          float64 `json:"em"`           // device pixels per em of math
	Color       string  `json:"color"`        // "#rrggbb"
	MaxCols     int     `json:"max_cols"`     // widest the image may be
	Baseline    float64 `json:"baseline"`     // text baseline, as a fraction of the cell height from its top
}

type response struct {
	NeedsDisplay bool   `json:"needs_display,omitempty"`
	OK           bool   `json:"ok"`
	Error        string `json:"error,omitempty"`
	Cols         int    `json:"cols,omitempty"`
	Rows         int    `json:"rows,omitempty"`
	PNG          string `json:"png,omitempty"` // base64
}

var (
	renderer = raster.NewRenderer()
	encoder  = png.Encoder{CompressionLevel: png.BestSpeed}
)

func render(req request) (resp response) {
	defer func() {
		if r := recover(); r != nil {
			resp = response{Error: fmt.Sprintf("termtex panic: %v", r)}
		}
	}()
	if req.CellW <= 0 || req.CellH <= 0 || req.Em <= 0 {
		return response{Error: "cw, ch and em must be positive"}
	}
	node, err := tex.Parse(req.Tex)
	if err != nil {
		return response{Error: err.Error()}
	}
	if node == nil {
		return response{Error: "empty formula"}
	}
	opts := tex.RenderOptions{FontSize: layoutSize, Padding: 0, DisplayMode: req.Display}
	page := tex.BuildPage(node, opts)
	if len(page.Prims) == 0 {
		return response{Error: "nothing to draw"}
	}

	scale := req.Em / layoutEm
	cw, ch := float64(req.CellW), float64(req.CellH)
	// Page coordinates have y = 0 on the baseline and grow downward.
	ascent := -page.MinY
	descent := page.MinY + page.Height
	if ascent < 0 {
		ascent = 0
	}
	if descent < 0 {
		descent = 0
	}

	var cols, rows int
	var originX, originY float64 // page coordinates of the image's top-left

	if req.Display {
		if req.MaxCols > 0 && page.Width*scale > float64(req.MaxCols)*cw {
			scale = float64(req.MaxCols) * cw / page.Width
		}
		cols = int(math.Ceil(page.Width * scale / cw))
		// At least a quarter of a row of air above and below, so consecutive
		// lines of a derivation do not touch and no blank lines are needed.
		rows = int(math.Ceil((page.Height*scale + 0.5*ch) / ch))
		if cols < 1 {
			cols = 1
		}
		if rows < 1 {
			rows = 1
		}
		pxH := float64(rows) * ch
		// Flush left (the caller indents with spaces), centered vertically.
		originX = page.MinX
		originY = page.MinY - (pxH/scale-page.Height)/2
	} else {
		rows = 1
		base := req.Baseline
		if base <= 0 || base >= 1 {
			base = 0.78
		}
		above, below := ch*base, ch*(1-base)
		fit := 1.0
		if ascent*scale > above {
			fit = math.Min(fit, above/(ascent*scale))
		}
		if descent*scale > below {
			fit = math.Min(fit, below/(descent*scale))
		}
		anchored := true
		if fit < 0.8 {
			// Too tall to sit on the baseline without becoming tiny: use the
			// whole row instead and center the ink in it.
			fit = math.Min(1, ch/(page.Height*scale))
			anchored = false
		}
		// Even centering the ink cannot keep this formula legible in one row.
		// Ask the caller for a display request before rasterizing it.
		if req.AutoDisplay && fit < 0.70 {
			return response{NeedsDisplay: true}
		}
		scale *= fit
		if req.MaxCols > 0 && page.Width*scale > float64(req.MaxCols)*cw {
			scale = float64(req.MaxCols) * cw / page.Width
		}
		// A sixth of a cell of air on each side keeps math off the letters.
		side := cw / 6
		cols = int(math.Ceil((page.Width*scale + 2*side) / cw))
		if cols < 1 {
			cols = 1
		}
		pxW := float64(cols) * cw
		originX = page.MinX - (pxW/scale-page.Width)/2
		if anchored {
			originY = -math.Round(above) / scale
		} else {
			originY = page.MinY - (ch/scale-page.Height)/2
		}
	}

	pxW, pxH := cols*req.CellW, rows*req.CellH
	mask := renderer.Render(page.Prims, raster.Options{
		Width: pxW, Height: pxH, Scale: scale, MinX: originX, MinY: originY,
	})
	fg := raster.ParseColor(req.Color, image.White)
	pix := renderer.StraightRGBA(mask, fg)
	img := &image.NRGBA{Pix: pix, Stride: pxW * 4, Rect: image.Rect(0, 0, pxW, pxH)}

	var buf bytes.Buffer
	if err := encoder.Encode(&buf, img); err != nil {
		return response{Error: err.Error()}
	}
	return response{OK: true, Cols: cols, Rows: rows, PNG: base64.StdEncoding.EncodeToString(buf.Bytes())}
}

func main() {
	if len(os.Args) > 1 {
		switch os.Args[1] {
		case "--version", "-v":
			fmt.Printf("mtrain-math-termtex %s\n", version)
			return
		case "--check":
			resp := render(request{Tex: `\frac{a}{b}`, Display: true, CellW: 10, CellH: 20, Em: 20})
			if !resp.OK {
				fmt.Fprintln(os.Stderr, resp.Error)
				os.Exit(1)
			}
			fmt.Println("termtex ready")
			return
		default:
			fmt.Fprintln(os.Stderr, "usage: mtrain-math-termtex [--check | --version] (JSON lines on stdin/stdout)")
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
