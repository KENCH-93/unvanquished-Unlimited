/*
cg_buildzone.cpp - holographic boundary of the human build zones (union of reactor + repeater spheres).
CPU polys: for each zone source, the sphere/floor intersection circle is sampled, samples inside another
zone are dropped, consecutive valid samples become a ground strip + a short vertical veil.
Geometry is cached; per frame we only re-submit it with a distance-faded alpha.
*/
#include "common/Common.h"
#include "common/cm/cm_public.h"
#include "cg_local.h"

#include <algorithm>
#include <vector>

namespace {

constexpr float TWO_PI_F           = 6.28318530718f;
constexpr float SAMPLE_STEP        = 40.0f;   // arc length between samples
constexpr float STRIP_HALF_WIDTH   = 3.0f;    // ground strip is 6u wide
constexpr float GROUND_LIFT        = 1.0f;    // avoids z-fighting with the floor
constexpr float VEIL_HEIGHT        = 40.0f;
constexpr float MAX_HEIGHT_JUMP    = 24.0f;   // break the line on steps/cliffs
constexpr float FLOOR_DEPTH        = 512.0f;  // max distance below the source to look for a floor
constexpr float MIN_FLOOR_NORMAL   = 0.3f;
constexpr float DASH_PERIOD        = 128.0f;  // world units per texture repeat along u
constexpr float FADE_NEAR          = 1200.0f; // fully visible below
constexpr float FADE_FAR           = 2500.0f; // gone beyond
constexpr int   REBUILD_MIN_MS     = 500;
constexpr int   PREVIEW_REBUILD_MS = 100;
constexpr float PREVIEW_MOVE_EPS   = 4.0f;
constexpr float PREVIEW_ALPHA      = 0.45f;
constexpr int   MAX_SOURCES        = 32;
constexpr int   MAX_POLYS_PER_SET  = 3000;
// texture rows (v=0 is the top row of the PNG): bright band near the top, veil fades towards v=1
constexpr float V_BAND             = 0.05f;
constexpr float V_VEIL_TOP         = 0.98f;
constexpr float COLOR_R = 0.30f, COLOR_G = 0.75f, COLOR_B = 1.0f;

struct Source
{
	vec3_t origin;
	float  radius;
};

struct Seg
{
	vec3_t p0, p1, mid; // ground points (already lifted)
	float  rad0[ 2 ], rad1[ 2 ]; // horizontal radial unit vectors at p0 / p1
	float  u0, u1;
};

struct ZoneSet
{
	std::vector<Source> sources;
	std::vector<Seg>    segs;
	int                 lastBuildTime = -100000;
};

ZoneSet     s_real;
ZoneSet     s_preview;
qhandle_t   s_edgeShader;

// preview state, set by CG_GhostBuildable
int         s_previewNoteTime = -1;
buildable_t s_previewBuildable = BA_NONE;
vec3_t      s_previewOrigin;
buildable_t s_builtPreviewBuildable = BA_NONE;
vec3_t      s_builtPreviewOrigin;
int         s_builtPreviewRealStamp = -1;

byte ToByte( float f )
{
	return byte( std::max( 0.0f, std::min( 1.0f, f ) ) * 255.0f + 0.5f );
}

float DistanceFade( float d )
{
	if ( d <= FADE_NEAR ) return 1.0f;
	if ( d >= FADE_FAR ) return 0.0f;
	float t = ( FADE_FAR - d ) / ( FADE_FAR - FADE_NEAR );
	return t * t * ( 3.0f - 2.0f * t );
}

bool ShouldDraw()
{
	if ( !cg.snap ) return false;

	const playerState_t &ps = cg.snap->ps;

	return CG_MyTeam() == TEAM_HUMANS
	    && ps.persistant[ PERS_SPECSTATE ] == SPECTATOR_NOT
	    && !( ps.pm_flags & PMF_FOLLOW )
	    && ps.pm_type != PM_INTERMISSION
	    && ps.stats[ STAT_HEALTH ] > 0
	    && cg.predictedPlayerState.weapon == WP_HBUILD;
}

// A source is active like on the server: spawned + powered + alive, and a reactor must be active.
void GatherSources( std::vector<Source> &out )
{
	out.clear();
	bool reactorActive = false;

	for ( int i = 0; i < MAX_GENTITIES; i++ )
	{
		const centity_t *cent = &cg_entities[ i ];

		if ( !cent->valid ) continue;

		const entityState_t &es = cent->currentState;

		if ( es.eType != entityType_t::ET_BUILDABLE ) continue;

		const bool isReactor = es.modelindex == BA_H_REACTOR;

		if ( !isReactor && es.modelindex != BA_H_REPEATER ) continue;

		constexpr int need = EF_B_SPAWNED | EF_B_POWERED;

		if ( ( es.eFlags & need ) != need || ( es.eFlags & EF_DEAD ) ) continue;

		if ( int( out.size() ) >= MAX_SOURCES ) break;

		Source s;
		VectorCopy( cent->lerpOrigin, s.origin );
		s.radius = isReactor ? REACTOR_BUILD_RANGE : REPEATER_BUILD_RANGE;
		out.push_back( s );
		reactorActive |= isReactor;
	}

	if ( !reactorActive ) out.clear(); // no active reactor = no zone at all (same as G_IsInBuildZone)
}

bool SameSources( const std::vector<Source> &a, const std::vector<Source> &b )
{
	if ( a.size() != b.size() ) return false;

	for ( size_t i = 0; i < a.size(); i++ )
	{
		if ( Distance( a[ i ].origin, b[ i ].origin ) > 0.5f || fabsf( a[ i ].radius - b[ i ].radius ) > 0.5f )
		{
			return false;
		}
	}

	return true;
}

// Floor under the sphere boundary at angle (cs, sn). The horizontal radius is corrected for the sphere:
// at floor height dz the boundary circle has radius sqrt(r^2 - dz^2); iterate twice.
// World-only trace (CM_BoxTrace, not CG_Trace) so buildables/players do not lift the line.
bool FindFloor( const Source &src, float cs, float sn, vec3_t out )
{
	static const float upOffsets[] = { 96.0f, 24.0f }; // second try when the first start is inside a ceiling/hill

	for ( float up : upOffsets )
	{
		float rh = src.radius;
		bool  startSolid = false;

		for ( int iter = 0; iter < 3; iter++ )
		{
			vec3_t start = { src.origin[ 0 ] + cs * rh, src.origin[ 1 ] + sn * rh, src.origin[ 2 ] + up };
			vec3_t end = { start[ 0 ], start[ 1 ], src.origin[ 2 ] - FLOOR_DEPTH };
			trace_t tr;

			CM_BoxTrace( &tr, start, end, nullptr, nullptr, 0, MASK_DEADSOLID, 0, traceType_t::TT_AABB );

			if ( tr.startsolid || tr.allsolid ) { startSolid = true; break; }
			if ( tr.fraction >= 1.0f || tr.plane.normal[ 2 ] < MIN_FLOOR_NORMAL ) return false;

			const float dz = tr.endpos[ 2 ] - src.origin[ 2 ];

			if ( fabsf( dz ) >= src.radius - 1.0f ) return false;

			const float newRh = sqrtf( src.radius * src.radius - dz * dz );

			if ( fabsf( newRh - rh ) < 2.0f || iter == 2 )
			{
				out[ 0 ] = src.origin[ 0 ] + cs * newRh;
				out[ 1 ] = src.origin[ 1 ] + sn * newRh;
				out[ 2 ] = tr.endpos[ 2 ];
				return true;
			}

			rh = newRh;
		}

		if ( !startSolid ) return false;
	}

	return false;
}

bool InsideOtherZone( const vec3_t p, const std::vector<Source> &all, int selfIdx )
{
	for ( int i = 0; i < int( all.size() ); i++ )
	{
		if ( i == selfIdx ) continue;

		const float r = all[ i ].radius - 1.0f; // epsilon: keep the line on the exact boundary shared by two zones

		if ( DistanceSquared( p, all[ i ].origin ) < r * r ) return true;
	}

	return false;
}

void BuildRing( const Source &src, const std::vector<Source> &all, int selfIdx, std::vector<Seg> &out )
{
	const float circumference = TWO_PI_F * src.radius;
	const int   n = std::max( 24, std::min( 400, int( ceilf( circumference / SAMPLE_STEP ) ) ) );
	// integer number of dash periods on the whole circle so u is continuous across the seam
	const int   periods = std::max( 1, int( roundf( circumference / DASH_PERIOD ) ) );

	struct Sample { vec3_t p; float cs, sn; bool ok; };
	std::vector<Sample> smp( n );

	for ( int i = 0; i < n; i++ )
	{
		const float a = TWO_PI_F * float( i ) / float( n );
		Sample &s = smp[ i ];

		s.cs = cosf( a );
		s.sn = sinf( a );
		s.ok = FindFloor( src, s.cs, s.sn, s.p ) && !InsideOtherZone( s.p, all, selfIdx );

		if ( s.ok ) s.p[ 2 ] += GROUND_LIFT;
	}

	for ( int i = 0; i < n; i++ )
	{
		const int j = ( i + 1 ) % n;
		const Sample &a = smp[ i ];
		const Sample &b = smp[ j ];

		if ( !a.ok || !b.ok ) continue;
		if ( fabsf( a.p[ 2 ] - b.p[ 2 ] ) > MAX_HEIGHT_JUMP ) continue;

		Seg g;
		VectorCopy( a.p, g.p0 );
		VectorCopy( b.p, g.p1 );
		VectorAdd( a.p, b.p, g.mid );
		VectorScale( g.mid, 0.5f, g.mid );
		g.rad0[ 0 ] = a.cs; g.rad0[ 1 ] = a.sn;
		g.rad1[ 0 ] = b.cs; g.rad1[ 1 ] = b.sn;
		g.u0 = float( periods ) * float( i ) / float( n );
		g.u1 = float( periods ) * float( i + 1 ) / float( n );
		out.push_back( g );
	}
}

void PushVert( std::vector<polyVert_t> &v, float x, float y, float z, float u, float t, float a, float gain )
{
	polyVert_t pv;

	pv.xyz[ 0 ] = x; pv.xyz[ 1 ] = y; pv.xyz[ 2 ] = z;
	pv.st[ 0 ] = u;  pv.st[ 1 ] = t;
	pv.modulate[ 0 ] = ToByte( COLOR_R * a * gain );
	pv.modulate[ 1 ] = ToByte( COLOR_G * a * gain );
	pv.modulate[ 2 ] = ToByte( COLOR_B * a * gain );
	pv.modulate[ 3 ] = ToByte( a );
	v.push_back( pv );
}

void Submit( const ZoneSet &z, float scale )
{
	static std::vector<polyVert_t> verts; // reused every frame, no allocation once warmed up

	verts.clear();

	for ( const Seg &s : z.segs )
	{
		const float a = DistanceFade( Distance( cg.refdef.vieworg, s.mid ) ) * scale;

		if ( a < 0.01f ) continue;
		if ( int( verts.size() ) >= MAX_POLYS_PER_SET * 4 ) break;

		const float w = STRIP_HALF_WIDTH;

		// ground strip (bright band row)
		PushVert( verts, s.p0[ 0 ] - s.rad0[ 0 ] * w, s.p0[ 1 ] - s.rad0[ 1 ] * w, s.p0[ 2 ], s.u0, V_BAND, a, 1.0f );
		PushVert( verts, s.p0[ 0 ] + s.rad0[ 0 ] * w, s.p0[ 1 ] + s.rad0[ 1 ] * w, s.p0[ 2 ], s.u0, V_BAND, a, 1.0f );
		PushVert( verts, s.p1[ 0 ] + s.rad1[ 0 ] * w, s.p1[ 1 ] + s.rad1[ 1 ] * w, s.p1[ 2 ], s.u1, V_BAND, a, 1.0f );
		PushVert( verts, s.p1[ 0 ] - s.rad1[ 0 ] * w, s.p1[ 1 ] - s.rad1[ 1 ] * w, s.p1[ 2 ], s.u1, V_BAND, a, 1.0f );

		// vertical veil
		PushVert( verts, s.p0[ 0 ], s.p0[ 1 ], s.p0[ 2 ], s.u0, V_BAND, a, 0.8f );
		PushVert( verts, s.p1[ 0 ], s.p1[ 1 ], s.p1[ 2 ], s.u1, V_BAND, a, 0.8f );
		PushVert( verts, s.p1[ 0 ], s.p1[ 1 ], s.p1[ 2 ] + VEIL_HEIGHT, s.u1, V_VEIL_TOP, a, 0.8f );
		PushVert( verts, s.p0[ 0 ], s.p0[ 1 ], s.p0[ 2 ] + VEIL_HEIGHT, s.u0, V_VEIL_TOP, a, 0.8f );
	}

	if ( !verts.empty() )
	{
		trap_R_AddPolysToScene( s_edgeShader, 4, verts.data(), int( verts.size() / 4 ) );
	}
}

void RebuildReal( const std::vector<Source> &now )
{
	s_real.sources = now;
	s_real.segs.clear();

	for ( int i = 0; i < int( now.size() ); i++ )
	{
		BuildRing( now[ i ], now, i, s_real.segs );
	}

	s_real.lastBuildTime = cg.time;
}

void RebuildPreview()
{
	Source src;

	VectorCopy( s_previewOrigin, src.origin );
	src.radius = s_previewBuildable == BA_H_REACTOR ? REACTOR_BUILD_RANGE : REPEATER_BUILD_RANGE;

	s_preview.segs.clear();
	BuildRing( src, s_real.sources, -1, s_preview.segs ); // parts already inside a real zone are not drawn

	s_builtPreviewBuildable = s_previewBuildable;
	VectorCopy( s_previewOrigin, s_builtPreviewOrigin );
	s_builtPreviewRealStamp = s_real.lastBuildTime;
	s_preview.lastBuildTime = cg.time;
}

} // namespace

void CG_BuildZone_Register()
{
	s_edgeShader = trap_R_RegisterShader( "gfx/buildzone/edge", RSF_DEFAULT );
	s_real = ZoneSet();
	s_preview = ZoneSet();
	s_previewNoteTime = -1;
	s_builtPreviewBuildable = BA_NONE;
	s_builtPreviewRealStamp = -1;
}

void CG_BuildZone_NotePreview( buildable_t buildable, const vec3_t origin )
{
	s_previewNoteTime = cg.time;
	s_previewBuildable = buildable;
	VectorCopy( origin, s_previewOrigin );
}

void CG_AddBuildZones()
{
	if ( !s_edgeShader || !ShouldDraw() ) return;

	// Real zones: rebuild only when the set of active sources changes (throttled to REBUILD_MIN_MS).
	static std::vector<Source> now;

	GatherSources( now );

	if ( !SameSources( now, s_real.sources ) && cg.time - s_real.lastBuildTime >= REBUILD_MIN_MS )
	{
		RebuildReal( now );
	}

	Submit( s_real, 1.0f );

	// Blueprint preview: only for repeater/reactor ghosts, recomputed when the ghost moved or the zones changed.
	if ( s_previewNoteTime == cg.time )
	{
		const bool changed = s_builtPreviewBuildable != s_previewBuildable
		                  || Distance( s_builtPreviewOrigin, s_previewOrigin ) > PREVIEW_MOVE_EPS
		                  || s_builtPreviewRealStamp != s_real.lastBuildTime;

		if ( changed && cg.time - s_preview.lastBuildTime >= PREVIEW_REBUILD_MS )
		{
			RebuildPreview();
		}

		if ( s_builtPreviewBuildable != BA_NONE )
		{
			Submit( s_preview, PREVIEW_ALPHA * ( 0.85f + 0.15f * sinf( float( cg.time ) * 0.006f ) ) );
		}
	}
	else
	{
		s_builtPreviewBuildable = BA_NONE; // force a rebuild the next time a ghost appears
	}
}
