package main

import (
	"bytes"
	"encoding/base64"
	"image"
	"image/color"
	"image/png"
	"os/exec"
	"testing"
)

func requireTeX(t *testing.T) {
	t.Helper()
	for _, tool := range []string{"latex", "dvipng"} {
		if _, err := exec.LookPath(tool); err != nil {
			t.Skipf("%s is not installed", tool)
		}
	}
}

func renderedImage(t *testing.T, req request) (response, image.Image) {
	t.Helper()
	resp := render(req)
	if !resp.OK {
		t.Fatalf("render %q: %s", req.Tex, resp.Error)
	}
	data, err := base64.StdEncoding.DecodeString(resp.PNG)
	if err != nil {
		t.Fatal(err)
	}
	img, err := png.Decode(bytes.NewReader(data))
	if err != nil {
		t.Fatal(err)
	}
	return resp, img
}

func inkBounds(img image.Image) image.Rectangle {
	bounds := image.Rectangle{}
	for y := img.Bounds().Min.Y; y < img.Bounds().Max.Y; y++ {
		for x := img.Bounds().Min.X; x < img.Bounds().Max.X; x++ {
			_, _, _, a := img.At(x, y).RGBA()
			if a > 0 {
				bounds = bounds.Union(image.Rect(x, y, x+1, y+1))
			}
		}
	}
	return bounds
}

func TestBaselineTransparencyAndColor(t *testing.T) {
	requireTeX(t)
	req := request{Tex: "x", CellW: 10, CellH: 24, Em: 20, Color: "#123456", Baseline: 0.6}
	_, low := renderedImage(t, req)
	req.Baseline = 0.8
	_, high := renderedImage(t, req)
	a, b := inkBounds(low), inkBounds(high)
	if a.Empty() || b.Min.Y-a.Min.Y != 5 || a.Size() != b.Size() {
		t.Fatalf("changing the baseline should translate the same glyph by 5px: %v, %v", a, b)
	}
	transparent, ink := false, false
	for y := 0; y < high.Bounds().Dy(); y++ {
		for x := 0; x < high.Bounds().Dx(); x++ {
			c := color.NRGBAModel.Convert(high.At(x, y)).(color.NRGBA)
			if c.A == 0 {
				transparent = true
			}
			if c.A == 255 {
				ink = true
				if c.R != 0x12 || c.G != 0x34 || c.B != 0x56 {
					t.Fatalf("wrong foreground: %v", c)
				}
			}
		}
	}
	if !transparent || !ink {
		t.Fatal("expected transparent padding and opaque foreground")
	}
}

func TestCellSizingAndPromotion(t *testing.T) {
	requireTeX(t)
	for _, cell := range []image.Point{{7, 14}, {9, 19}, {13, 26}} {
		req := request{Tex: `\frac{1}{1+\frac{1}{x}}`, CellW: cell.X, CellH: cell.Y, Em: float64(2 * cell.X), AutoDisplay: true, MaxCols: 12}
		if resp := render(req); !resp.NeedsDisplay {
			t.Fatalf("tall formula should be promoted: %+v", resp)
		}
		req.Display = true
		resp, img := renderedImage(t, req)
		if img.Bounds().Dx() != resp.Cols*cell.X || img.Bounds().Dy() != resp.Rows*cell.Y || resp.Cols > 12 {
			t.Fatalf("image does not fit cells: %+v", resp)
		}
		if inkBounds(img).Empty() {
			t.Fatal("rendered an empty formula")
		}
		req.Display, req.AutoDisplay = false, false
		req.Tex = `a+b+c+d+e+f+g+h+i+j+k+l+m+n`
		resp, img = renderedImage(t, req)
		if resp.Rows != 1 || resp.Cols > 12 || img.Bounds().Dy() != cell.Y {
			t.Fatal("inline formula overflowed its cell allocation")
		}
	}
}
