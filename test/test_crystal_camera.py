"""The Crystal camera never goes into the rock, a crystal or the floor.

Its shots are closed forms of the scene clock (``crystalCamera`` in
``CRYSTAL_BODY``), so the whole path can be sampled at once: one pass, drawn
by ``puikit.gpu.Offscreen``, puts the camera at a different time in every
pixel and writes how far it is from the nearest surface - the rock and the
crystals as the volume bake reads them, exact, and the floor. Skipped where
there is no GPU device or no shader compiler.
"""

import unittest

import pytest

from puikit.backends._metal import HAVE_METAL

from xefm import background_crystal as crystal

metal_only = pytest.mark.skipif(not HAVE_METAL, reason="Metal unavailable")

#: Samples: W x H times, DT seconds apart (over 200 shots).
W, H, DT = 512, 8, 2.0
#: The written distance is clamped to this, so a byte is RANGE / 255 apart.
RANGE = 0.5
#: Nearest the camera may come to a surface. It is meant to skim the rock:
#: the single orbit it had before the shots came within 0.022.
CLEARANCE = 0.03

PROBE = """
vec4 xefm_probe(vec4 pos) {
    float i = floor(pos.x) + floor(pos.y) * resolution.x;
    vec3 ro, tgt;
    crystalCamera(START + i * %(dt)r, ro, tgt);
    float d = min(min(rockBase(ro, 5), crystals(ro)), ro.y);
    return vec4(clamp(d / %(range)r, 0.0, 1.0), 0.0, 0.0, 1.0);
}
"""


def _probe_graph():
    from puikit.gpu import graph as g

    from xefm import background_lens as lens
    from xefm.background_graph import Step, build

    source = (lens.HELPERS_GLSL + lens.SLOT_HASH_GLSL + lens._looks_graph(40.0, 9.0)
              + crystal._OPTIONS_GRAPH
              + crystal.CRYSTAL_BODY.replace("// @LAYOUT@", crystal._layout_constants())
              + lens.LENS_INPUTS_GRAPH + lens.LENS_GLSL
              + PROBE % dict(dt=DT, range=RANGE))
    table = g.Buffer("lens_looks", lens.looks_buffer((crystal.crystal_look(),)), usage="uniform")
    return build(source, [Step("xefm_probe", g.SCREEN)], label="crystal-camera",
                 params=(g.Param("exposure", "float", 1.25),), buffers=(table,), theme=True,
                 shared={11: g.Block({"EXPOSURE": g.param("exposure")}),
                         lens.LENS_LOOKS_BINDING: table.name})


@metal_only
class CrystalCamera(unittest.TestCase):

    def test_clear_of_every_surface(self):
        from puikit import gpu, shaderc
        if not gpu.Offscreen.available():
            self.skipTest("no GPU device")
        if not shaderc.available():
            self.skipTest("no shader compiler and no shader bundle")
        px = gpu.Offscreen(_probe_graph()).render(W, H, time=0.0, seed=0.0, scale=1.0)
        near = [(px[i] / 255 * RANGE, i // 4) for i in range(0, len(px), 4)]
        d, at = min(near)
        self.assertGreaterEqual(d, CLEARANCE,
                                f"the camera comes {d:.3f} from a surface at t={at * DT:.0f} s")
