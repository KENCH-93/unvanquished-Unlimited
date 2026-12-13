// Spike trap — creep stain (same as under alien buildings)
models/buildables/spike_trap/spike_trap
{
	polygonOffset
	cull none
	{
		map models/buildables/spike_trap/creep_d
		blendFunc blend
		alphaFunc GE128
		rgbGen identity
	}
}

models/buildables/bamboo/bamboo
{
	{
		map models/buildables/bamboo/bamboo.jpg
		rgbGen lightingDiffuse
	}
}

models/buildables/bush/bush
{
	cull none
	{
		map models/buildables/bush/bush.tga
		alphaFunc GE128
		rgbGen lightingDiffuse
	}
}

// Translucent variant used when the local alien is inside the bush (alpha comes from
// refEntity.shaderRGBA). alphaFunc must be GT0: the GLSL tests texA*entityAlpha, GE128 would
// cull the whole model as soon as the entity alpha drops under 0.5. No depthWrite on purpose
// (see through the leaves).
models/buildables/bush/bush_inside
{
	cull none
	{
		map models/buildables/bush/bush.tga
		rgbGen lightingDiffuse
		alphaGen entity
		alphaFunc GT0
		blendFunc blend
	}
}

models/buildables/flagh/flag
{
	{
		map models/buildables/flagh/flag.jpg
		rgbGen lightingDiffuse
	}
}

models/buildables/flower/flower
{
	{
		map models/buildables/flower/flower.jpg
		rgbGen lightingDiffuse
	}
}

models/buildables/grass/grass
{
	cull none
	{
		map models/buildables/grass/grass.tga
		alphaFunc GE128
		rgbGen lightingDiffuse
	}
}

// Translucent variant used when the local alien is inside the grass (alpha comes from
// refEntity.shaderRGBA). alphaFunc must be GT0: the GLSL tests texA*entityAlpha, GE128 would
// cull the whole model as soon as the entity alpha drops under 0.5. No depthWrite on purpose
// (see through the leaves).
models/buildables/grass/grass_inside
{
	cull none
	{
		map models/buildables/grass/grass.tga
		rgbGen lightingDiffuse
		alphaGen entity
		alphaFunc GT0
		blendFunc blend
	}
}

models/buildables/tree/leaves
{
	cull none
	{
		map models/buildables/tree/leaves.tga
		alphaFunc GE128
		rgbGen lightingDiffuse
	}
}

models/buildables/tree/wood
{
	{
		map models/buildables/tree/wood.tga
		rgbGen lightingDiffuse
	}
}

// Human buildables — redirect .jpg skin references to .crn files from res-tremulous
textures/tremor/vented_1.jpg
{
	{
		map textures/tremor/vented_1
		rgbGen lightingDiffuse
	}
}

textures/tremor/metal_panels.jpg
{
	{
		map textures/tremor/metal_panels
		rgbGen lightingDiffuse
	}
}

textures/nexus6/p_01.jpg
{
	{
		map textures/nexus6/p_01
		rgbGen lightingDiffuse
	}
}

textures/niveus/blackwall.jpg
{
	{
		map textures/niveus/blackwall
		rgbGen lightingDiffuse
	}
}

textures/karith/pallette_side.tga
{
	{
		map textures/karith/pallette_side
		rgbGen lightingDiffuse
	}
}

textures/karith/pallette_top.tga
{
	{
		map textures/karith/pallette_top
		rgbGen lightingDiffuse
	}
}

textures/karith/mtl_rst.jpg
{
	{
		map textures/karith/mtl_rst
		rgbGen lightingDiffuse
	}
}

textures/karith/palette_front.jpg
{
	{
		map textures/karith/palette_front
		rgbGen lightingDiffuse
	}
}

textures/nexus6/e8base_blue.jpg
{
	{
		map textures/nexus6/e8base_blue
		rgbGen lightingDiffuse
	}
}

textures/nexus6/e8base_red.jpg
{
	{
		map textures/nexus6/e8base_red
		rgbGen lightingDiffuse
	}
}

textures/karith/bdirt.jpg
{
	{
		map textures/karith/bdirt
		rgbGen lightingDiffuse
	}
}

// Tesla Generator RCZ (tourelle sci-fi, models/buildables/tesla/tesla.md3) —
// généré par Buildable RCZ/tools/build_tesla.py, identique au pack RCZ Tremulous.
models/buildables/tesla/tesla_rcz
{
	{
		map models/buildables/tesla/tesla_rcz.jpg
		rgbGen lightingDiffuse
	}
	{
		map models/buildables/tesla/tesla_rcz_env.jpg
		blendfunc filter
		rgbGen identity
		tcGen environment
	}
}

models/buildables/tesla/tesla_rcz_glow
{
	nopicmip
	{
		map models/buildables/tesla/tesla_rcz_fx.jpg
		rgbGen wave sin 0.8 0.2 0 1.5
		tcMod scroll 0.1 0.4
	}
}

models/buildables/tesla/tesla_rcz_core
{
	cull disable
	nopicmip
	{
		map models/buildables/tesla/tesla_rcz_fx.jpg
		blendfunc add
		rgbGen wave sin 0.85 0.15 0 2
		tcMod scroll 0.3 0.7
	}
}

models/buildables/tesla/tesla_rcz_spark
{
	cull disable
	nopicmip
	{
		map models/buildables/tesla/tesla_rcz_spark.jpg
		blendfunc add
		rgbGen wave sawtooth 0.3 1.0 0 3
		tcMod scroll 1.5 0
	}
}

// Tesla Generator — shaders from Tremulous
models/tremulous/buildables/tesla/tesla_main
{
	{
		map models/tremulous/buildables/tesla/tesla_main
		rgbGen lightingDiffuse
	}
	{
		map models/tremulous/buildables/overmind/ref2
		blendfunc filter
		rgbGen identity
		tcGen environment
	}
}

models/tremulous/buildables/tesla/tesla_ball
{
	{
		map models/tremulous/buildables/tesla/tesla_ball
		rgbGen wave sin 0.7 0.3 0 0.5
		tcGen environment
	}
}

models/tremulous/buildables/tesla/tesla_grill
{
	{
		map models/tremulous/buildables/tesla/tesla_grill
		rgbGen wave sin 0.2 0.8 0 0.4
	}
}

models/tremulous/buildables/tesla/tesla_spark
{
	cull disable
	{
		map models/tremulous/buildables/tesla/tesla_spark
		blendfunc add
		rgbGen wave sawtooth 0.3 1.0 0 3
		tcMod scroll 0.5 0
	}
}

// Sprites of the bush/grass bullet-pass particles (particles/buildables/decor/*).
// Particle color/alpha reach the shader as vertex color (Tess_SurfaceSprite copies
// refEntity.shaderRGBA), so rgbGen/alphaGen vertex. blend (not alphaFunc) for the fade-out.
gfx/decor/bush_leaf
{
	cull none
	nopicmip
	entityMergable
	{
		map gfx/decor/bush_leaf.tga
		blendFunc blend
		rgbGen vertex
		alphaGen vertex
	}
}

gfx/decor/grass_blade
{
	cull none
	nopicmip
	entityMergable
	{
		map gfx/decor/grass_blade.tga
		blendFunc blend
		rgbGen vertex
		alphaGen vertex
	}
}
