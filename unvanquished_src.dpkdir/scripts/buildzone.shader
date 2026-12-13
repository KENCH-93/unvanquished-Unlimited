// Human build zone boundary (cg_buildzone.cpp): polys with per-vertex RGBA.
// Texture rows (v): v~0.05 = bright band (ground line), then a veil fading to transparent at v=1.
gfx/buildzone/edge
{
	nopicmip
	cull none
	polygonOffset
	{
		map gfx/buildzone/edge.png
		blendFunc add
		rgbGen vertex
		alphaGen vertex
		tcMod scroll 0.12 0
	}
}
