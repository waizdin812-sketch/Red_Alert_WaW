# -*- coding: utf-8 -*-
"""VXL 体素渲染器。

从 basereader.py 的 MixReader 中迁移出的渲染相关函数，
包含 C 库加速渲染和纯 Python 软件渲染两种实现。
"""

import os
import ctypes
import struct

import numpy as np
from PIL import Image

from launcher_lib.utils.formats.palette import load_pal, load_vpl


class VxlRenderer:
    """VXL 体素渲染器，提供 C 库加速和纯 Python 两种渲染方式。"""

    _c_lib = None
    _c_lib_loaded = False
    _c_preloaded = False

    @classmethod
    def _load_c_library(cls):
        """加载 C 共享库（仅加载一次）"""
        if cls._c_lib_loaded:
            return cls._c_lib
        cls._c_lib_loaded = True

        import platform
        import subprocess
        import logging

        # 确定 C 源文件和共享库路径
        base_dir = os.path.dirname(os.path.abspath(__file__))
        # C 源文件在项目根目录
        project_root = os.path.abspath(os.path.join(base_dir, '..', '..'))
        c_file = os.path.join(project_root, 'vxl_renderer.c')

        if not os.path.exists(c_file):
            logging.warning(f'C 渲染器源文件不存在: {c_file}')
            return None

        is_windows = platform.system() == 'Windows'
        if is_windows:
            so_file = os.path.join(project_root, 'vxl_renderer.dll')
            compile_cmd = ['gcc', '-shared', '-O2', '-o', so_file, c_file, '-lm']
        else:
            so_file = os.path.join(project_root, 'libvxl_renderer.so')
            compile_cmd = ['gcc', '-shared', '-fPIC', '-O2', '-o', so_file, c_file, '-lm']

        # 检查是否需要编译
        need_compile = not os.path.exists(so_file)
        if not need_compile:
            if os.path.getmtime(c_file) > os.path.getmtime(so_file):
                need_compile = True

        if need_compile:
            try:
                result = subprocess.run(compile_cmd, capture_output=True, text=True)
                if result.returncode != 0:
                    logging.warning(f'C 渲染器编译失败: {result.stderr}')
                    return None
            except FileNotFoundError:
                logging.warning('未找到 gcc 编译器，无法编译 C 渲染器')
                return None

        try:
            lib = ctypes.CDLL(so_file)

            # preload_tank
            lib.preload_tank.argtypes = [
                ctypes.c_char_p, ctypes.c_char_p,  # body_vxl, body_hva
                ctypes.c_char_p, ctypes.c_char_p,  # tur_vxl, tur_hva
                ctypes.c_char_p, ctypes.c_char_p,  # barl_vxl, barl_hva
                ctypes.c_char_p, ctypes.c_char_p,  # pal, vpl
            ]
            lib.preload_tank.restype = ctypes.c_int

            # render_tank_fast
            lib.render_tank_fast.argtypes = [
                ctypes.c_float, ctypes.c_float, ctypes.c_int,
                ctypes.POINTER(ctypes.c_uint8),
            ]
            lib.render_tank_fast.restype = None

            cls._c_lib = lib
            return lib
        except Exception as e:
            logging.warning(f'加载 C 渲染器失败: {e}')
            return None

    @classmethod
    def preload_vxl_files(cls, body_vxl_path, body_hva_path,
                          tur_vxl_path, tur_hva_path,
                          barl_vxl_path='', barl_hva_path='',
                          pal_path='', vpl_path=''):
        """预加载所有 VXL/HVA/PAL/VPL 文件到 C 库（只需调用一次）

        参数:
          body_vxl_path: 车身 VXL 文件路径
          body_hva_path: 车身 HVA 文件路径
          tur_vxl_path:  炮塔 VXL 文件路径
          tur_hva_path:  炮塔 HVA 文件路径
          barl_vxl_path: 炮管 VXL 文件路径（可选，空字符串表示无炮管）
          barl_hva_path: 炮管 HVA 文件路径（可选，空字符串表示无炮管）
          pal_path:      PAL 调色板文件路径
          vpl_path:      VPL 光照表文件路径

        返回:
          bool: 是否成功
        """
        lib = cls._load_c_library()
        if lib is None:
            return False

        def _encode(p):
            return p.encode('utf-8') if isinstance(p, str) else p

        ret = lib.preload_tank(
            _encode(body_vxl_path), _encode(body_hva_path),
            _encode(tur_vxl_path), _encode(tur_hva_path),
            _encode(barl_vxl_path), _encode(barl_hva_path),
            _encode(pal_path), _encode(vpl_path),
        )
        cls._c_preloaded = (ret == 1)
        return cls._c_preloaded

    @classmethod
    def render_vxl_fast(cls, rotation_deg=0.0, turret_rotation_deg=0.0,
                        frame=0, canvas_size=256):
        """使用预加载的 C 库数据快速渲染 VXL

        必须先调用 preload_vxl_files() 预加载数据。

        参数:
          rotation_deg:         车身旋转角度（度）
          turret_rotation_deg:  炮塔相对车身的旋转角度（度）
          frame:                HVA 动画帧索引
          canvas_size:          画布尺寸（当前固定 256）

        返回:
          PIL.Image (RGBA)，渲染失败返回 None
        """
        import math

        if not cls._c_preloaded or cls._c_lib is None:
            return None

        rotation_rad = math.radians(rotation_deg)
        turret_rotation_rad = math.radians(turret_rotation_deg)

        buf_size = 256 * 256 * 4
        output_buf = (ctypes.c_uint8 * buf_size)()

        cls._c_lib.render_tank_fast(
            ctypes.c_float(rotation_rad),
            ctypes.c_float(turret_rotation_rad),
            frame,
            output_buf,
        )

        # 将 RGBA 缓冲区转为 numpy 数组
        rgba = np.frombuffer(output_buf, dtype=np.uint8).reshape(256, 256, 4).copy()

        # 裁剪透明区域
        bg_r, bg_g, bg_b = rgba[0, 0, 0], rgba[0, 0, 1], rgba[0, 0, 2]
        bg_color_arr = np.array([bg_r, bg_g, bg_b, 255], dtype=np.uint8)
        mask = np.any(rgba != bg_color_arr, axis=2)

        if not np.any(mask):
            return None

        rows = np.any(mask, axis=1)
        cols = np.any(mask, axis=0)
        rmin, rmax = np.where(rows)[0][[0, -1]]
        cmin, cmax = np.where(cols)[0][[0, -1]]

        pad = 4
        rmin = max(0, rmin - pad)
        rmax = min(255, rmax + pad)
        cmin = max(0, cmin - pad)
        cmax = min(255, cmax + pad)

        cropped = rgba[rmin:rmax+1, cmin:cmax+1].copy()
        bg_mask = np.all(cropped[:, :, :3] == [bg_r, bg_g, bg_b], axis=2)
        cropped[bg_mask, 3] = 0

        return Image.fromarray(cropped, 'RGBA')

    @staticmethod
    def render_vxl(vxl_result, limb_index='all',
                   canvas_size=256, frame=0,
                   remap_color=None, light_dir=None,
                   rotation_deg=0.0,
                   hva_result=None,
                   extra_vxls=None, pal_path=None, vpl_path=None,
                   # 以下参数保留兼容性但不再使用
                   azimuth=None, elevation=None, scale=None,
                   bg_color=None, ambient=None, diffuse=None,
                   outline=None, external_palette=None, external_vpl=None,
                   turret_rotation_deg=0.0, crop=True):
        """将 VXL 体素模型渲染为 2D 图像

        完全按照官方 vxl-renderer-master (gdi.cpp / shaders.hlsl) 实现：
        - 官方等距投影公式
        - 深度缓冲（Z-buffer）
        - VPL 法线查找表光照
        - HSV 阵营色重映射
        - 背面剔除

        支持多个 VXL 文件合并渲染（如车身+炮塔）。

        参数:
          vxl_result: _parse_vxl / findvxl / findvxl_fromfile 返回的字典（主体）
          limb_index: 要渲染的肢体索引，默认 'all' 渲染所有肢体。
                      设为整数可只渲染指定肢体
          canvas_size: 画布尺寸（正方形），默认 256
          frame:      HVA 动画帧索引，默认 0
          remap_color: 阵营色 (R, G, B)，范围 0-255。
                      也支持预设字符串: 'red'/'blue'/'green'/'yellow'/'orange'/'purple'
                      默认 None 不进行阵营色重映射
          light_dir:  光照方向向量 (x, y, z)，默认使用官方值 (0.2013022, 0.9101138, -0.3621709)
          rotation_deg: 绕 Z 轴旋转角度（度），默认 0.0
          hva_result: 主体 VXL 对应的 HVA 动画数据（findhva 返回的字典）。
                      HVA 包含每个 limb 的变换矩阵（位置、旋转），对于多部件渲染至关重要。
                      如果为 None，则使用 VXL tailer 中的内嵌矩阵。
          extra_vxls: 额外的 VXL 结果列表，用于合并渲染多个部件（如炮塔）。
                      格式: [(vxl_result2, hva_result2), ...] 或 [vxl_result2, ...]
                      每个元素可以是:
                        - (vxl_result, hva_result) 元组：VXL + HVA 数据
                        - (vxl_result, hva_result, limb_index) 元组：指定 limb
                        - vxl_result 字典：无 HVA，使用 VXL 内嵌矩阵
          pal_path:   unittem.pal 文件路径（推荐显式指定）
          vpl_path:   voxels.vpl 文件路径（推荐显式指定）
        返回:
          PIL.Image (RGBA)，渲染失败返回 None
        """
        import math
        import os
        import logging

        if vxl_result is None:
            return None

        # ============================================================
        # 官方 256 个法线向量（来自 normals.h）
        # ============================================================
        _GAME_NORMALS = [
            (0.526578, -0.359621, -0.770317), (0.150482, 0.435984, 0.887284),
            (0.414195, 0.738255, -0.532374), (0.075152, 0.916249, -0.393498),
            (-0.316149, 0.930736, -0.183793), (-0.773819, 0.623334, -0.11251),
            (-0.900842, 0.428537, -0.069568), (-0.998942, -0.010971, 0.044665),
            (-0.979761, -0.15767, -0.123324), (-0.911274, -0.362371, -0.19562),
            (-0.624069, -0.720941, -0.301301), (-0.310173, -0.809345, -0.498752),
            (0.146613, -0.815819, -0.559414), (-0.716516, -0.694356, -0.066888),
            (0.503972, -0.114202, -0.856137), (0.455491, 0.872627, -0.176211),
            (-0.00501, -0.114373, -0.993425), (-0.104675, -0.327701, -0.938965),
            (0.560412, 0.752589, -0.345756), (-0.060576, 0.821628, -0.566796),
            (-0.302341, 0.797007, -0.522847), (-0.671543, 0.67074, -0.314863),
            (-0.778401, -0.128357, 0.614505), (-0.92405, 0.278382, -0.261985),
            (-0.699773, -0.550491, -0.455278), (-0.568248, -0.517189, -0.640008),
            (0.054098, -0.932864, -0.356143), (0.758382, 0.572893, -0.310888),
            (0.00362, 0.305026, -0.952337), (-0.06085, -0.986886, -0.149511),
            (0.63523, 0.045478, -0.770983), (0.521705, 0.241309, -0.818287),
            (0.269404, 0.635425, -0.723641), (0.045676, 0.672754, -0.738455),
            (-0.180511, 0.674657, -0.715719), (-0.397131, 0.63664, -0.661042),
            (-0.552004, 0.472515, -0.687038), (-0.77217, 0.08309, -0.62996),
            (-0.669819, -0.119533, -0.73284), (-0.540455, -0.318444, -0.778782),
            (-0.386135, -0.522789, -0.759994), (-0.261466, -0.688567, -0.676395),
            (-0.019412, -0.696103, -0.71768), (0.303569, -0.481844, -0.821993),
            (0.681939, -0.195129, -0.7049), (-0.244889, -0.116562, -0.962519),
            (0.800759, -0.022979, -0.598546), (-0.370275, 0.095584, -0.923991),
            (-0.330671, -0.326578, -0.88544), (-0.16322, -0.527579, -0.833679),
            (0.12639, -0.313146, -0.941257), (0.349548, -0.272226, -0.896498),
            (0.239918, -0.085825, -0.966992), (0.390845, 0.081537, -0.916838),
            (0.255267, 0.268697, -0.928785), (0.146245, 0.480438, -0.864749),
            (-0.326016, 0.478456, -0.815349), (-0.469682, -0.112519, -0.875636),
            (0.81844, -0.25852, -0.513151), (-0.474318, 0.292238, -0.830433),
            (0.778943, 0.395842, -0.486371), (0.624094, 0.393773, -0.67487),
            (0.740886, 0.203834, -0.639953), (0.480217, 0.565768, -0.670297),
            (0.38093, 0.424535, -0.821378), (-0.093422, 0.501124, -0.860318),
            (-0.236485, 0.296198, -0.925387), (-0.131531, 0.093959, -0.986849),
            (-0.823562, 0.295777, -0.484006), (0.611066, -0.624304, -0.486664),
            (0.069496, -0.52033, -0.851133), (0.226522, -0.664879, -0.711775),
            (0.471308, -0.568904, -0.673957), (0.388425, -0.742624, -0.54556),
            (0.783675, -0.480729, -0.393385), (0.962394, 0.135676, -0.235349),
            (0.876607, 0.172034, -0.449406), (0.633405, 0.589793, -0.500941),
            (0.182276, 0.800658, -0.570721), (0.177003, 0.764134, 0.620297),
            (-0.544016, 0.675515, -0.497721), (-0.679297, 0.286467, -0.675642),
            (-0.590391, 0.091369, -0.801929), (-0.82436, -0.133124, -0.550189),
            (-0.715794, -0.334542, -0.612961), (0.174286, -0.892484, 0.416049),
            (-0.082528, -0.837123, -0.540753), (0.283331, -0.880874, -0.379189),
            (0.675134, -0.426627, -0.601817), (0.84372, -0.512335, -0.160156),
            (0.977304, -0.098556, -0.18752), (0.846295, 0.522672, -0.102947),
            (0.677141, 0.721325, -0.145501), (0.320965, 0.870892, -0.372194),
            (-0.178978, 0.911533, -0.370236), (-0.447169, 0.826701, -0.341474),
            (-0.703203, 0.496328, -0.509081), (-0.977181, 0.063563, -0.202674),
            (-0.87817, -0.412938, 0.241455), (-0.835831, -0.35855, -0.415728),
            (-0.499174, -0.693433, -0.519592), (-0.188789, -0.923753, -0.333225),
            (0.192254, -0.969361, -0.152896), (0.51594, -0.783907, -0.345392),
            (0.905925, -0.300952, -0.297871), (0.991112, -0.127746, 0.037107),
            (0.995135, 0.098424, -0.004383), (0.760123, 0.646277, 0.067367),
            (0.205221, 0.95958, -0.192591), (-0.04275, 0.979513, -0.196791),
            (-0.438017, 0.898927, 0.008492), (-0.821994, 0.480785, -0.305239),
            (-0.899917, 0.08171, -0.428337), (-0.926612, -0.144618, -0.347096),
            (-0.79366, -0.557792, -0.242839), (-0.43135, -0.847779, -0.308558),
            (-0.005492, -0.965, 0.262193), (0.587905, -0.804026, -0.08894),
            (0.699493, -0.667686, -0.254765), (0.889303, 0.359795, -0.282291),
            (0.780972, 0.197037, 0.592672), (0.520121, 0.506696, 0.687557),
            (0.403895, 0.693961, 0.59606), (-0.154983, 0.899236, 0.40909),
            (-0.657338, 0.537168, 0.528543), (-0.746195, 0.334091, 0.575827),
            (-0.624952, -0.049144, 0.779115), (0.318141, -0.254715, 0.913185),
            (-0.555897, 0.405294, 0.725752), (-0.794434, 0.099406, 0.59916),
            (-0.640361, -0.689463, 0.338495), (-0.126713, -0.734095, 0.66712),
            (0.105457, -0.780817, 0.615795), (0.407993, -0.480916, 0.776055),
            (0.695136, -0.54512, 0.468647), (0.973191, -0.006489, 0.229908),
            (0.946894, 0.317509, -0.050799), (0.563583, 0.825612, 0.027183),
            (0.325773, 0.945423, 0.006949), (-0.171821, 0.985097, -0.007815),
            (-0.670441, 0.739939, 0.054769), (-0.822981, 0.554962, 0.121322),
            (-0.966193, 0.117857, 0.229307), (-0.953769, -0.294704, 0.058945),
            (-0.864387, -0.502728, -0.010015), (-0.530609, -0.842006, -0.097366),
            (-0.162618, -0.984075, 0.071772), (0.081447, -0.996011, 0.036439),
            (0.745984, -0.665963, 0.000762), (0.942057, -0.329269, -0.064106),
            (0.939702, -0.28109, 0.194803), (0.771214, 0.55067, 0.319363),
            (0.641348, 0.73069, 0.234021), (0.080682, 0.996691, 0.009879),
            (-0.046725, 0.976643, 0.209725), (-0.531076, 0.821001, 0.209562),
            (-0.695815, 0.65599, 0.292435), (-0.976122, 0.216709, -0.014913),
            (-0.961661, -0.144129, 0.233314), (-0.772084, -0.613647, 0.165299),
            (-0.4496, -0.83606, 0.314426), (-0.3927, -0.914616, 0.096247),
            (0.390589, -0.91947, 0.04489), (0.582529, -0.799198, 0.148127),
            (0.866431, -0.489812, 0.096864), (0.904587, 0.111498, 0.41145),
            (0.953537, 0.23233, 0.191806), (0.497311, 0.770803, 0.398177),
            (0.194066, 0.95632, 0.218611), (0.422876, 0.882276, 0.206797),
            (-0.373797, 0.849566, 0.372174), (-0.534497, 0.714023, 0.4522),
            (-0.881827, 0.23716, 0.407598), (-0.904948, -0.014069, 0.425289),
            (-0.751827, -0.512817, 0.414458), (-0.501015, -0.697917, 0.511758),
            (-0.23519, -0.925923, 0.295555), (0.228983, -0.95394, 0.193819),
            (0.734025, -0.634898, 0.241062), (0.913753, -0.063253, -0.401316),
            (0.905735, -0.161487, 0.391875), (0.85893, 0.342446, 0.380749),
            (0.624486, 0.607581, 0.490777), (0.289264, 0.857479, 0.425508),
            (0.069968, 0.902169, 0.425671), (-0.28618, 0.9407, 0.182165),
            (-0.574013, 0.805119, -0.149309), (0.111258, 0.099718, -0.988776),
            (-0.305393, -0.944228, -0.12316), (-0.601166, -0.789576, 0.123163),
            (-0.290645, -0.81214, 0.505919), (-0.06492, -0.877163, 0.475785),
            (0.408301, -0.862216, 0.299789), (0.566097, -0.725566, 0.391264),
            (0.839364, -0.427387, 0.335869), (0.8189, -0.041305, 0.572448),
            (0.719784, 0.414997, 0.556497), (0.881744, 0.45027, 0.140659),
            (0.401823, -0.89822, -0.178152), (-0.05402, 0.791344, 0.60898),
            (-0.293774, 0.763994, 0.574465), (-0.450798, 0.610347, 0.651351),
            (-0.638221, 0.186694, 0.746873), (-0.87287, -0.257127, 0.414708),
            (-0.587257, -0.52171, 0.618828), (-0.353658, -0.641974, 0.680291),
            (0.041649, -0.611273, 0.790323), (0.348342, -0.779183, 0.521087),
            (0.499167, -0.622441, 0.602826), (0.790019, -0.303831, 0.5325),
            (0.660118, 0.060733, 0.748702), (0.604921, 0.294161, 0.73996),
            (0.385697, 0.379346, 0.841032), (0.239693, 0.207876, 0.948332),
            (0.012623, 0.258532, 0.96592), (-0.100557, 0.457147, 0.883688),
            (0.046967, 0.628588, 0.776319), (-0.430391, -0.445405, 0.785097),
            (-0.434291, -0.196228, 0.879139), (-0.256637, -0.336867, 0.905902),
            (-0.131372, -0.15891, 0.978514), (0.102379, -0.208767, 0.972592),
            (0.195687, -0.450129, 0.871258), (0.627319, -0.423148, 0.653771),
            (0.687439, -0.171583, 0.705682), (0.27592, -0.021255, 0.960946),
            (0.459367, 0.157466, 0.874178), (0.285395, 0.583184, 0.760556),
            (-0.812174, 0.460303, 0.358461), (-0.189068, 0.641223, 0.743698),
            (-0.338875, 0.47648, 0.811252), (-0.920994, 0.347186, 0.176727),
            (0.040639, 0.024465, 0.998874), (-0.739132, -0.353747, 0.57319),
            (-0.603512, -0.286615, 0.74406), (-0.188676, -0.547059, 0.815554),
            (-0.026045, -0.39782, 0.917094), (0.267897, -0.649041, 0.712023),
            (0.518246, -0.284891, 0.806386), (0.493451, -0.066533, 0.867225),
            (-0.328188, 0.140251, 0.934143), (-0.328188, 0.140251, 0.934143),
            (-0.328188, 0.140251, 0.934143), (-0.328188, 0.140251, 0.934143),
            (-0.328188, 0.140251, 0.934143), (0.0, 0.0, 1.0),
            (0.0, 0.0, 1.0), (0.0, 0.0, 1.0),
            (0.0, 0.0, 1.0), (0.0, 0.0, 1.0),
            (0.0, 0.0, 1.0), (0.0, 0.0, 1.0),
            (0.0, 0.0, 1.0), (0.0, 0.0, 1.0),
            (0.0, 0.0, 1.0), (0.0, 0.0, 1.0),
        ]

        # ============================================================
        # 数学工具函数
        # ============================================================
        def _vec3_dot(a, b):
            return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]

        def _vec3_normalize(v):
            l = math.sqrt(v[0]**2 + v[1]**2 + v[2]**2)
            if l < 1e-10:
                return (0.0, 0.0, 0.0)
            return (v[0]/l, v[1]/l, v[2]/l)

        def _mat3x4_transform_point(mat, point):
            """行向量 [x, y, z, 1] * M"""
            x, y, z = point
            rx = x*mat[0][0] + y*mat[1][0] + z*mat[2][0] + mat[3][0]
            ry = x*mat[0][1] + y*mat[1][1] + z*mat[2][1] + mat[3][1]
            rz = x*mat[0][2] + y*mat[1][2] + z*mat[2][2] + mat[3][2]
            return (rx, ry, rz)

        def _mat4x4_transform_vec(mat, vec):
            """方向向量变换 (w=0)"""
            x, y, z = vec
            rx = x*mat[0][0] + y*mat[1][0] + z*mat[2][0]
            ry = x*mat[0][1] + y*mat[1][1] + z*mat[2][1]
            rz = x*mat[0][2] + y*mat[1][2] + z*mat[2][2]
            return (rx, ry, rz)

        def _mat4x4_multiply(a, b):
            """4x4 矩阵乘法（行主序）"""
            result = [[0.0]*4 for _ in range(4)]
            for i in range(4):
                for j in range(4):
                    s = 0.0
                    for k in range(4):
                        s += a[i][k] * b[k][j]
                    result[i][j] = s
            return result

        def _build_identity():
            return [[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]

        def _build_translation(tx, ty, tz):
            return [[1,0,0,0],[0,1,0,0],[0,0,1,0],[tx,ty,tz,1]]

        def _build_scale(sx, sy, sz):
            return [[sx,0,0,0],[0,sy,0,0],[0,0,sz,0],[0,0,0,1]]

        def _build_rotation_z(angle_deg):
            rad = math.radians(angle_deg)
            c, s = math.cos(rad), math.sin(rad)
            return [[c,s,0,0],[-s,c,0,0],[0,0,1,0],[0,0,0,1]]

        def _build_rotation_x(angle_deg):
            rad = math.radians(angle_deg)
            c, s = math.cos(rad), math.sin(rad)
            return [[1,0,0,0],[0,c,s,0],[0,-s,c,0],[0,0,0,1]]

        def _build_base_matrix(hva_matrix, scale_vec, tailer_scale):
            """构建 base 矩阵（来自 gdi.cpp）
            base.m[row][col] = matrix._data[col][row] (前3x3)
            base.m[3][col] = matrix._data[col][3] * scale_vec[col] * tailer.scale
            """
            mat = hva_matrix  # 3x4: mat[row][col]
            sx, sy, sz = scale_vec
            return [
                [mat[0][0], mat[1][0], mat[2][0], 0.0],
                [mat[0][1], mat[1][1], mat[2][1], 0.0],
                [mat[0][2], mat[1][2], mat[2][2], 0.0],
                [mat[0][3]*sx*tailer_scale, mat[1][3]*sy*tailer_scale,
                 mat[2][3]*sz*tailer_scale, 1.0],
            ]

        def _vxl_projection(canvas_w, canvas_h, position):
            """官方等距投影公式（gdi.cpp）"""
            x, y, z = position
            sqrt2 = math.sqrt(2.0)
            sqrt3 = math.sqrt(3.0)
            f = 5000.0
            sx = canvas_w/2.0 + (x - y)/sqrt2
            sy = canvas_h/2.0 + (x + y)/2.0/sqrt2 - z*sqrt3/2.0
            sz = sqrt3/2.0/f * (4000.0*sqrt2/3.0 - (x+y)/sqrt2 - z/sqrt3)
            return (sx, sy, sz)

        def _rgb_to_hsv(r, g, b):
            """与 shaders.hlsl 中的 RGBtoHSV 完全一致"""
            if g < b:
                P = (b, g, -1.0, 2.0/3.0)
            else:
                P = (g, b, 0.0, -1.0/3.0)
            if r < P[0]:
                Q = (P[0], P[1], P[3], r)
            else:
                Q = (r, P[1], P[2], P[0])
            eps = 1e-10
            C = Q[0] - min(Q[3], Q[1])
            H = abs((Q[3] - Q[1]) / (6.0*C + eps) + Q[2])
            S = C / (Q[0] + eps)
            V = Q[0]
            return (H, S, V)

        def _hsv_to_rgb(h, s, v):
            """与 shaders.hlsl 中的 HSVtoRGB 一致"""
            R = abs(h*6.0 - 3.0) - 1.0
            G = 2.0 - abs(h*6.0 - 2.0)
            B = 2.0 - abs(h*6.0 - 4.0)
            R = max(0.0, min(1.0, R))
            G = max(0.0, min(1.0, G))
            B = max(0.0, min(1.0, B))
            return ((R-1)*s+1)*v, ((G-1)*s+1)*v, ((B-1)*s+1)*v

        # ============================================================
        # 加载调色板和 VPL
        # ============================================================
        def _resolve_palette_and_vpl(vxl_res, ext_pal, ext_pal_path, ext_vpl_path, ext_vpl=None):
            """加载 PAL 调色板和 VPL 法线查找表"""
            # ---- 加载 VPL ----
            vpl_data = None
            # 优先使用已解析的 vpl dict
            if ext_vpl is not None and isinstance(ext_vpl, dict):
                vpl_data = ext_vpl
            elif ext_vpl_path is not None:
                try:
                    vpl_data = load_vpl(ext_vpl_path)
                except Exception as e:
                    logging.warning(f'加载 VPL 文件失败: {ext_vpl_path}, {e}')
            if vpl_data is None:
                for _p in ['voxels.vpl',
                           os.path.join(os.path.dirname(__file__), '..', '..', 'voxels.vpl'),
                           os.path.join(os.getcwd(), 'voxels.vpl')]:
                    try:
                        _p = os.path.abspath(_p)
                        if os.path.exists(_p):
                            vpl_data = load_vpl(_p)
                            break
                    except Exception:
                        continue

            # ---- 加载 PAL ----
            palette = None
            if ext_pal is not None:
                if isinstance(ext_pal, (list, tuple)):
                    if len(ext_pal) == 768 and not isinstance(ext_pal[0], (tuple, list)):
                        palette = [(ext_pal[i*3], ext_pal[i*3+1], ext_pal[i*3+2]) for i in range(256)]
                    elif len(ext_pal) == 256 and isinstance(ext_pal[0], (tuple, list)):
                        palette = list(ext_pal)
            if palette is None and ext_pal_path is not None:
                try:
                    pal_flat = load_pal(ext_pal_path)
                    palette = [(pal_flat[i*3], pal_flat[i*3+1], pal_flat[i*3+2]) for i in range(256)]
                except Exception as e:
                    logging.warning(f'加载 PAL 文件失败: {ext_pal_path}, {e}')
            if palette is None:
                for _p in ['unittem.pal',
                           os.path.join(os.path.dirname(__file__), '..', '..', 'unittem.pal'),
                           os.path.join(os.getcwd(), 'unittem.pal')]:
                    try:
                        _p = os.path.abspath(_p)
                        if os.path.exists(_p):
                            pal_flat = load_pal(_p)
                            palette = [(pal_flat[i*3], pal_flat[i*3+1], pal_flat[i*3+2]) for i in range(256)]
                            break
                    except Exception:
                        continue
            if palette is None:
                pal = vxl_res.get('palette', [])
                if pal and not all(r == 0 and g == 0 and b == 0 for r, g, b in pal):
                    palette = list(pal)
            if palette is None:
                palette = [(i, i, i) for i in range(256)]
            return palette, vpl_data

        palette, vpl_data = _resolve_palette_and_vpl(
            vxl_result, external_palette, pal_path, vpl_path, external_vpl)

        # ---- 解析 remap_color ----
        _preset_colors = {
            'red': (252, 0, 0), 'blue': (50, 80, 200), 'green': (30, 180, 50),
            'yellow': (220, 200, 30), 'orange': (220, 130, 20), 'purple': (150, 40, 180),
        }
        _resolved_remap = None
        if remap_color is not None:
            if isinstance(remap_color, str):
                _resolved_remap = _preset_colors.get(remap_color.lower(), (252, 0, 0))
            else:
                _resolved_remap = remap_color

        # ---- 统一 VPL 数据格式 ----
        # basereader 的 load_vpl 返回 normal_table/num_sections
        # standalone 的 load_vpl 返回 sections/section_count
        # 这里统一为 sections/section_count
        vpl_sections = None
        vpl_section_count = 0
        if vpl_data is not None:
            if 'sections' in vpl_data:
                vpl_sections = vpl_data['sections']
                vpl_section_count = vpl_data.get('section_count', len(vpl_sections))
            elif 'normal_table' in vpl_data:
                vpl_sections = vpl_data['normal_table']
                vpl_section_count = vpl_data.get('num_sections', len(vpl_sections))

        # ============================================================
        # 收集所有需要渲染的 (vxl_result, hva_result) 对
        # 每个 VXL 需要关联自己的 HVA，这样每个 limb 才能找到正确的变换矩阵
        # ============================================================
        def _collect_limb_indices(vxl_res, l_index):
            """返回 limb 索引列表"""
            limbs = vxl_res.get('limbs', [])
            if l_index == 'all':
                return list(range(len(limbs)))
            elif isinstance(l_index, int) and l_index < len(limbs):
                return [l_index]
            return []

        # all_render_items: [(limb, section_idx, hva_data), ...]
        # limb: _parse_vxl 返回的 limb 字典
        # section_idx: 该 limb 在 VXL 中的索引（用于查找 HVA 矩阵）
        # hva_data: 对应的 HVA 数据（可以为 None）
        all_render_items = []

        # 主体 VXL
        main_limbs = vxl_result.get('limbs', [])
        for idx in _collect_limb_indices(vxl_result, limb_index):
            all_render_items.append((main_limbs[idx], idx, hva_result))
        main_render_count = len(all_render_items)

        # 添加额外的 VXL 部件
        if extra_vxls:
            for item in extra_vxls:
                extra_vxl = None
                extra_hva = None
                extra_li = 'all'
                if isinstance(item, (list, tuple)):
                    # (vxl_result, hva_result) 或 (vxl_result, hva_result, limb_index)
                    if len(item) >= 1:
                        extra_vxl = item[0]
                    if len(item) >= 2:
                        # 第二个元素：如果是 dict 则为 HVA，如果是 int/str 则为 limb_index
                        if isinstance(item[1], dict):
                            extra_hva = item[1]
                        elif isinstance(item[1], (int, str)):
                            extra_li = item[1]
                    if len(item) >= 3 and isinstance(item[2], (int, str)):
                        extra_li = item[2]
                elif isinstance(item, dict):
                    extra_vxl = item
                else:
                    extra_vxl = item
                if extra_vxl is not None:
                    extra_limbs = extra_vxl.get('limbs', [])
                    for idx in _collect_limb_indices(extra_vxl, extra_li):
                        all_render_items.append((extra_limbs[idx], idx, extra_hva))

        if not all_render_items:
            return None

        # ============================================================
        # 设置渲染参数（完全按照 gdi.cpp）
        # ============================================================
        if light_dir is None:
            light_dir = (0.2013022, 0.9101138, -0.3621709)

        camera_dir = (1.0, 1.0, math.sqrt(2.0) / math.sqrt(3.0))
        alpha_d = 3.0

        lx, ly, lz = light_dir
        l2 = _vec3_normalize((lx, ly, lz + 1.0))

        W = canvas_size
        H = canvas_size

        # Keep the historical isometric view when elevation is omitted.  The
        # interactive model viewer supplies elevation to orbit above/below the
        # model; rotating the model around its origin is equivalent to orbiting
        # an orthographic camera around the same center.
        world = _build_rotation_z(rotation_deg)
        # Attached turret/barrel rotate together in model space, before the
        # body's world rotation. Keep a shared depth buffer and HVA placement.
        turret_rotation = _build_rotation_z(turret_rotation_deg)
        if elevation is not None:
            # 交互式查看器可自由环绕，不再把俯仰角限制在 ±75°。
            pitch = float(elevation)
            world = _mat4x4_multiply(world, _build_rotation_x(pitch))
        # RA2's voxel renderer gives the barrel a small local elevation.  The
        # barrel is the final attached part (body -> turret -> barrel); keep
        # this rotation local so its HVA placement remains unchanged.
        # Negative angle raises the muzzle in the renderer's coordinate
        # system (positive Y-axis rotation points it downward).
        barrel_pitch = math.radians(-6.0)
        barrel_pitch_m = [
            [math.cos(barrel_pitch), 0.0, -math.sin(barrel_pitch), 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [math.sin(barrel_pitch), 0.0, math.cos(barrel_pitch), 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ]

        # 颜色缓冲和深度缓冲
        color_buffer = np.zeros((H, W, 4), dtype=np.uint8)
        zbuffer = np.full((H, W), float('inf'), dtype=np.float64)

        # 用调色板第 0 色填充背景
        bg_r, bg_g, bg_b = palette[0]
        color_buffer[:, :, 0] = bg_r
        color_buffer[:, :, 1] = bg_g
        color_buffer[:, :, 2] = bg_b
        color_buffer[:, :, 3] = 255

        # HVA/VXL 已经为车身、炮塔和炮管提供了同一模型坐标系中的装配
        # 位置。不要根据包围盒重叠率再次抬升部件：炮管应保持相对炮塔的
        # 原始位置，否则不同尺寸的模型会被错误拆开。
        _z_offsets = [0.0] * len(all_render_items)

        # ============================================================
        # 渲染每个 limb
        # ============================================================
        for _render_idx, (limb, section_idx, limb_hva) in enumerate(all_render_items):
            x_size = limb['x_size']
            y_size = limb['y_size']
            z_size = limb['z_size']
            voxels = limb.get('voxels', {})
            if not voxels:
                continue

            # NormalsMode=2 uses Tiberian Sun's 36-normal encoding.  Those
            # indices are incompatible with the RA2 256-normal table.  Build
            # normals from the voxel shell so legacy models retain VPL lighting
            # without falsely culling visible voxels.
            uses_ts_normals = limb.get('norm_type') == 2
            ts_surface_normals = limb.get('_ts_surface_normals')
            if uses_ts_normals:
                if ts_surface_normals is None:
                    occupied = {
                        (col_x, col_y, vox['z'])
                        for (col_x, col_y), col_voxels in voxels.items()
                        for vox in col_voxels
                    }
                    ts_surface_normals = {}
                    neighbor_directions = (
                        (-1, 0, 0), (1, 0, 0), (0, -1, 0),
                        (0, 1, 0), (0, 0, -1), (0, 0, 1),
                    )
                    for point in occupied:
                        nx = ny = nz = 0.0
                        px, py, pz = point
                        for dx_n, dy_n, dz_n in neighbor_directions:
                            if (px + dx_n, py + dy_n, pz + dz_n) not in occupied:
                                nx += dx_n
                                ny += dy_n
                                nz += dz_n
                        ts_surface_normals[point] = _vec3_normalize((nx, ny, nz))
                    limb['_ts_surface_normals'] = ts_surface_normals

            # ---- 构建 HVA 矩阵 ----
            # 优先使用 HVA 数据（包含正确的位置偏移），否则回退到 VXL tailer 内嵌矩阵
            if (limb_hva is not None
                    and section_idx < limb_hva.get('section_count', 0)):
                drawing_frame = frame if frame < limb_hva.get('frame_count', 1) else 0
                hva_matrix = limb_hva['matrices'][drawing_frame][section_idx]
            else:
                # 回退：使用 VXL tailer 中的内嵌 transform
                transform = limb.get('transform', [1,0,0,0, 0,1,0,0, 0,0,1,0])
                hva_matrix = [
                    [transform[0], transform[1], transform[2], transform[3]],
                    [transform[4], transform[5], transform[6], transform[7]],
                    [transform[8], transform[9], transform[10], transform[11]],
                ]

            min_bounds = limb.get('min_bounds', [0, 0, 0])
            max_bounds = limb.get('max_bounds', [x_size, y_size, z_size])
            limb_scale = limb.get('scale', 1.0 / max(x_size, y_size, z_size, 1))

            # scale_vec = (max_bound - min_bound) / vxl_dimension
            sx = (max_bounds[0] - min_bounds[0]) / x_size if x_size > 0 else 1.0
            sy = (max_bounds[1] - min_bounds[1]) / y_size if y_size > 0 else 1.0
            sz = (max_bounds[2] - min_bounds[2]) / z_size if z_size > 0 else 1.0
            scale_vec = (sx, sy, sz)

            translation_to_center = _build_translation(min_bounds[0], min_bounds[1], min_bounds[2])
            scale_mat = _build_scale(sx, sy, sz)
            base = _build_base_matrix(hva_matrix, scale_vec, limb_scale)

            # position_transform = translation_to_center * scale * base * world
            temp = _mat4x4_multiply(translation_to_center, scale_mat)
            # With a turret and barrel attached, the last extra part is the
            # barrel.  Apply pitch after HVA so the mounting point is preserved.
            is_barrel = (
                len(all_render_items) > len(main_limbs) + 1
                and _render_idx == len(all_render_items) - 1
            )
            temp = _mat4x4_multiply(temp, base)
            if is_barrel:
                temp = _mat4x4_multiply(temp, barrel_pitch_m)
            if _render_idx >= main_render_count:
                temp = _mat4x4_multiply(temp, turret_rotation)
            position_transform = _mat4x4_multiply(temp, world)

            # ---- 应用炮塔高度修正偏移 ----
            z_off = _z_offsets[_render_idx]
            if z_off != 0.0:
                # 在世界空间中沿 Z 轴平移：直接修改 position_transform 的平移行
                position_transform[3][2] += z_off

            # normal_transform = base * world
            normal_base = _mat4x4_multiply(base, barrel_pitch_m) if is_barrel else base
            if _render_idx >= main_render_count:
                normal_base = _mat4x4_multiply(normal_base, turret_rotation)
            normal_transform = _mat4x4_multiply(normal_base, world)

            # ---- 预计算 VPL 重索引表 ----
            vpl_reindex_table = [0] * 256
            if vpl_sections is not None:
                for ni in range(256):
                    normal = _GAME_NORMALS[ni]
                    tn = _mat4x4_transform_vec(normal_transform, normal)
                    cos_n_l = _vec3_dot(tn, light_dir)
                    cos_n_l2 = _vec3_dot(tn, l2)
                    f1 = max(0.0, cos_n_l)
                    denom = alpha_d - (alpha_d - 1.0) * cos_n_l2
                    f2_val = cos_n_l2 / denom if abs(denom) > 1e-10 else 0.0
                    f2 = max(0.0, f2_val)
                    vpl_table_idx = int(16.0 * (f1 + f2))
                    vpl_table_idx = min(vpl_section_count - 1, max(0, vpl_table_idx))
                    vpl_reindex_table[ni] = vpl_table_idx

            # ---- 预计算基向量 ----
            dx = _mat4x4_transform_vec(position_transform, (1.0, 0.0, 0.0))
            dy = _mat4x4_transform_vec(position_transform, (0.0, 1.0, 0.0))
            dz = _mat4x4_transform_vec(position_transform, (0.0, 0.0, 1.0))
            base_pt = _mat3x4_transform_point(position_transform, (0.0, 0.0, 0.0))

            # ---- 遍历体素 ----
            # _parse_vxl 格式: voxels = {(x,y): [{'z':..., 'color':..., 'normal':...}, ...]}
            for (col_x, col_y), col_voxels in voxels.items():
                for vox in col_voxels:
                    vz = vox['z']
                    color_idx = vox['color']
                    normal_idx = vox['normal']

                    if color_idx == 0:
                        continue

                    # 获取法线
                    if uses_ts_normals:
                        normal = ts_surface_normals.get((col_x, col_y, vz), (0.0, 0.0, 1.0))
                    else:
                        normal = _GAME_NORMALS[normal_idx] if normal_idx < len(_GAME_NORMALS) else (0, 0, 1)

                    # 变换法线
                    tn = _mat4x4_transform_vec(normal_transform, normal)

                    # 背面剔除
                    if not uses_ts_normals and _vec3_dot(tn, camera_dir) < 0.0:
                        continue

                    # 计算世界坐标
                    mx = base_pt[0] + col_x*dx[0] + col_y*dy[0] + vz*dz[0]
                    my = base_pt[1] + col_x*dx[1] + col_y*dy[1] + vz*dz[1]
                    mz = base_pt[2] + col_x*dx[2] + col_y*dy[2] + vz*dz[2]

                    # 投影
                    scr_x, scr_y, scr_z = _vxl_projection(W, H, (mx, my, mz))
                    buf_x = int(scr_x)
                    buf_y = int(scr_y)

                    if buf_x < 0 or buf_x >= W or buf_y < 0 or buf_y >= H:
                        continue

                    # 深度测试
                    if scr_z >= zbuffer[buf_y][buf_x]:
                        continue

                    # VPL 查表光照
                    if vpl_sections is not None:
                        if uses_ts_normals:
                            cos_n_l = _vec3_dot(tn, light_dir)
                            cos_n_l2 = _vec3_dot(tn, l2)
                            f1 = max(0.0, cos_n_l)
                            denom = alpha_d - (alpha_d - 1.0) * cos_n_l2
                            f2_val = cos_n_l2 / denom if abs(denom) > 1e-10 else 0.0
                            f2 = max(0.0, f2_val)
                            vpl_table_idx = int(16.0 * (f1 + f2))
                            vpl_table_idx = min(vpl_section_count - 1, max(0, vpl_table_idx))
                        else:
                            vpl_table_idx = vpl_reindex_table[normal_idx]
                        real_color_idx = vpl_sections[vpl_table_idx][color_idx]

                        # 阵营色处理（官方 shaders.hlsl pmain）
                        if _resolved_remap is not None and 16 <= real_color_idx < 32:
                            i_remap = real_color_idx - 16
                            pi = math.pi
                            h, s, v = _rgb_to_hsv(
                                _resolved_remap[0]/255.0,
                                _resolved_remap[1]/255.0,
                                _resolved_remap[2]/255.0)
                            s2 = s * math.sin(i_remap * pi/67.5 + pi/3.6)
                            v2 = v * math.cos(i_remap * 7.0*pi/270.0 + pi/9.0)
                            fr, fg, fb = _hsv_to_rgb(h,
                                                     max(0.0, min(1.0, s2)),
                                                     max(0.0, min(1.0, v2)))
                            final_r = max(0, min(255, int(fr * 255)))
                            final_g = max(0, min(255, int(fg * 255)))
                            final_b = max(0, min(255, int(fb * 255)))
                        else:
                            final_r, final_g, final_b = palette[real_color_idx]
                    else:
                        # 无 VPL 时直接使用调色板颜色
                        final_r, final_g, final_b = palette[color_idx]

                    color_buffer[buf_y][buf_x] = [final_r, final_g, final_b, 255]
                    zbuffer[buf_y][buf_x] = scr_z

        # ============================================================
        # 裁剪透明区域并返回 PIL Image
        # ============================================================
        bg_color_arr = np.array([bg_r, bg_g, bg_b, 255], dtype=np.uint8)
        mask = np.any(color_buffer != bg_color_arr, axis=2)

        if not np.any(mask):
            return None

        rows = np.any(mask, axis=1)
        cols = np.any(mask, axis=0)
        rmin, rmax = np.where(rows)[0][[0, -1]]
        cmin, cmax = np.where(cols)[0][[0, -1]]

        pad = 4
        rmin = max(0, rmin - pad)
        rmax = min(H - 1, rmax + pad)
        cmin = max(0, cmin - pad)
        cmax = min(W - 1, cmax + pad)

        cropped = (color_buffer[rmin:rmax+1, cmin:cmax+1].copy()
                   if crop else color_buffer.copy())
        bg_mask = np.all(cropped[:, :, :3] == [bg_r, bg_g, bg_b], axis=2)
        cropped[bg_mask, 3] = 0

        return Image.fromarray(cropped, 'RGBA')
