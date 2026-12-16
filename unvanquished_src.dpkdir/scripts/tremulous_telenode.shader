// Tremulous telenode (telenode.md3), taken from res-tremulous 1.2.3
// scripts/tremulous_buildables.shader. Uses overmind/ref2 for the reflection.

models/tremulous/buildables/telenode/telenode_top
{
	{
		map models/tremulous/buildables/telenode/telenode_top
		rgbGen lightingDiffuse
	}
	{
		map models/tremulous/buildables/overmind/ref2
		blendfunc filter
		rgbGen identity
		tcGen environment
	}
}

models/tremulous/buildables/telenode/energy
{
	{
		map models/tremulous/buildables/telenode/energy
		rgbGen wave inversesawtooth 0.2 0.4 0 1
		tcMod rotate 10
	}
}

models/tremulous/buildables/telenode/rep_cyl
{
	cull disable
	{
		map models/tremulous/buildables/telenode/rep_cyl
		blendfunc add
		rgbGen lightingDiffuse
		tcMod scroll 0.2 0
	}
	{
		map models/tremulous/buildables/telenode/lines2
		blendfunc add
		rgbGen identity
		tcMod scroll 0 0.2
	}
}

models/tremulous/buildables/telenode/telenode_parts
{
	{
		map models/tremulous/buildables/telenode/telenode_parts
		rgbGen lightingDiffuse
	}
	{
		map models/tremulous/buildables/overmind/ref2
		blendfunc filter
		rgbGen identity
		tcGen environment
	}
}
