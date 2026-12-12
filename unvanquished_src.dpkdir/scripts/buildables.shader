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
	{
		map models/buildables/bush/bush.jpg
		rgbGen lightingDiffuse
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
