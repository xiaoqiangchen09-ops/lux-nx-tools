# -*- coding: utf-8 -*-
"""火花位检查 v2 (2026-12-27): 对话框先选原图实体,
再选缩放后实体, 输入设定火花位, 逐面测距,
超差(容差0.002)报警.
v2 修复 (GitHub 用户审查): AskFaceProps 法向是下标5
(下标1是一阶导数, 旧版读错); AskStringInput 用
Python 两参数签名并检查取消响应, 输入失败不再默认
0.07/圆形继续; 取消选择时恢复原图显示."""
import NXOpen
import NXOpen.UF

TOL = 0.002

def select_body(ui, prompt):
    mask = [NXOpen.Selection.MaskTriple(
        NXOpen.UF.UFConstants.UF_solid_type, 0,
        NXOpen.UF.UFConstants.UF_UI_SEL_FEATURE_SOLID_BODY)]
    resp, obj, cursor = ui.SelectionManager.SelectObject(
        prompt, "火花位检查",
        NXOpen.Selection.SelectionScope.WorkPart,
        NXOpen.Selection.SelectionAction.ClearAndEnableSpecific,
        False, True, mask)
    if resp in (NXOpen.Selection.Response.ObjectSelected,
                NXOpen.Selection.Response.ObjectSelectedByName,
                NXOpen.Selection.Response.Ok):
        return obj
    return None

def ask_text(uf, ui, prompt, default):
    """AskStringInput, Python binding: two arguments
    (cue, default string); returns a tuple whose [0]
    is the typed string and whose [2] is the response
    code (3/5 = accepted, 1 = back, 2 = cancel).
    Returns the typed string, or None on cancel /
    back / any failure -- never a silent default."""
    try:
        ui.LockAccess()
    except Exception:
        pass
    try:
        ret = uf.Ui.AskStringInput(prompt, default)
    except Exception:
        return None
    finally:
        try:
            ui.UnlockAccess()
        except Exception:
            pass
    if isinstance(ret, (tuple, list)):
        if len(ret) >= 3 and ret[2] not in (3, 5):
            return None
        txt = ret[0] if ret else None
    else:
        txt = ret
    if txt is None:
        return None
    return str(txt).strip()


def main():
    sess = NXOpen.Session.GetSession()
    uf = NXOpen.UF.UFSession.GetUFSession()
    ui = NXOpen.UI.GetUI()
    lw = sess.ListingWindow
    orig = select_body(ui, "选择原图实体")
    if orig is None:
        lw.WriteLine("已取消: 未选原图"); return
    try:
        orig.Blank()
    except Exception:
        pass
    def _abort(msg):
        # never leave the original body blanked
        try:
            orig.Unblank()
        except Exception:
            pass
        lw.WriteLine(msg)
        try:
            ui.NXMessageBox.Show(
                "火花位检查",
                NXOpen.NXMessageBox.DialogType.Warning, msg)
        except Exception:
            pass
    scaled = select_body(ui, "选择缩放后实体")
    if scaled is None:
        _abort("已取消: 未选缩放图, 原图已恢复显示")
        return
    txt = ask_text(uf, ui, "设定火花位 (如 0.07)", "0.07")
    try:
        gap = abs(float(txt))
        if gap <= 0:
            raise ValueError("gap must be positive")
    except Exception:
        _abort("已取消: 火花位输入无效 ({0!r}), "
               "不按默认值继续检查".format(txt))
        return
    txt = ask_text(uf, ui, "缩放模式 0圆形 1方形 2球形", "0")
    try:
        mode = int(float(txt))
        if mode not in (0, 1, 2):
            raise ValueError("mode out of range")
    except Exception:
        _abort("已取消: 缩放模式输入无效 ({0!r}), "
               "不按默认圆形继续检查".format(txt))
        return
    mode_name = ["圆形", "方形", "球形"][mode if mode in (0,1,2) else 0]
    lw.WriteLine("=== 火花位检查 {0} GAP={1} TOL={2} ===".format(
        mode_name, gap, TOL))
    bad = 0
    max_dist = 0.0
    mode_err = [0.0, 0.0, 0.0]
    mode_cnt = 0
    axis_gaps = [[], [], []]
    r_diffs = []
    for idx, face in enumerate(scaled.GetFaces()):
        try:
            # match corresponding original face by centre
            # proximity, then measure face-to-face
            def _centre(_f):
                _uv = uf.Modeling.AskFaceUvMinmax(_f.Tag)
                _pr = uf.Modeling.AskFaceProps(
                    _f.Tag, [(_uv[0]+_uv[1])/2.0,
                             (_uv[2]+_uv[3])/2.0])
                return _pr[0]
            def _normal(_f):
                _uv = uf.Modeling.AskFaceUvMinmax(_f.Tag)
                _pr = uf.Modeling.AskFaceProps(
                    _f.Tag, [(_uv[0]+_uv[1])/2.0,
                             (_uv[2]+_uv[3])/2.0])
                _n = _pr[5]  # unit normal; [1] is du
                _l = sum(_x*_x for _x in _n) ** 0.5
                return [_x/_l for _x in _n]
            _c = _centre(face)
            try:
                _fn = _normal(face)
                _ftype = int(uf.Modeling.AskFaceData(face.Tag)[0])
            except Exception:
                _fn = None; _ftype = None
            _best = None; _bd = None
            for oface in orig.GetFaces():
                try:
                    _oc = _centre(oface)
                    if _fn is not None:
                        _on = _normal(oface)
                        _dot = abs(sum(_fn[i]*_on[i]
                                       for i in range(3)))
                        _otype = int(uf.Modeling.AskFaceData(
                            oface.Tag)[0])
                        if _dot < 0.99 or _otype != _ftype:
                            continue
                except Exception:
                    continue
                _dd = sum((_c[i]-_oc[i])**2 for i in range(3))
                if _bd is None or _dd < _bd:
                    _bd = _dd; _best = oface
            if _best is None:
                raise Exception("no matching original face")
            r = uf.Modeling.AskMinimumDist(
                face.Tag, _best.Tag, 0, [0.0,0.0,0.0],
                0, [0.0,0.0,0.0])
            dist = float(r[0]) if isinstance(r, (tuple, list)) else float(r)
            # analytic centre-point distance (exact for
            # plane/cylinder/sphere; face-face minimum
            # is polluted by trimmed edges)
            try:
                _od = uf.Modeling.AskFaceData(_best.Tag)
                _ot = int(_od[0])
                if _ot == 22 and _ftype == 22:
                    _on = _normal(_best); _oc = _centre(_best)
                    dist = abs(sum((_c[i]-_oc[i])*_on[i]
                                   for i in range(3)))
                elif _ot == 16 and _ftype == 16:
                    _a = [float(_x) for _x in _od[2]]
                    _al = sum(_x*_x for _x in _a) ** 0.5
                    _a = [_x/_al for _x in _a]
                    _p0 = [float(_x) for _x in _od[1]]
                    _w = [_c[i]-_p0[i] for i in range(3)]
                    _t = sum(_w[i]*_a[i] for i in range(3))
                    _rad = sum((_w[i]-_t*_a[i])**2
                               for i in range(3)) ** 0.5
                    dist = abs(_rad - float(_od[4]))
                elif _ot == 18 and _ftype == 18:
                    _ctr = [float(_x) for _x in _od[1]]
                    _rad = sum((_c[i]-_ctr[i])**2
                               for i in range(3)) ** 0.5
                    dist = abs(_rad - float(_od[4]))
            except Exception:
                pass
        except Exception as exc:
            lw.WriteLine("面{0}: 测量失败 {1}".format(idx+1, exc)); continue
        try:
            _d1 = uf.Modeling.AskFaceData(face.Tag)
            _d2 = uf.Modeling.AskFaceData(_best.Tag)
            if int(_d1[0]) == 16 and int(_d2[0]) == 16:
                _axis = _d1[2]
                if abs(_axis[2]) > 0.99:  # vertical side round
                    r_diffs.append(abs(float(_d1[4])
                                       - float(_d2[4])))
        except Exception:
            pass
        # expected normal distance by mode + face normal
        exp = gap
        try:
            uv = uf.Modeling.AskFaceUvMinmax(face.Tag)
            props = uf.Modeling.AskFaceProps(
                face.Tag, [(uv[0]+uv[1])/2.0, (uv[2]+uv[3])/2.0])
            n = props[5]  # unit normal; [1] is du
            ln = (n[0]**2 + n[1]**2 + n[2]**2) ** 0.5
            nx, ny = abs(n[0]/ln), abs(n[1]/ln)
            nz = abs(n[2]/ln)
            try:
                _ft = int(uf.Modeling.AskFaceData(face.Tag)[0])
            except Exception:
                _ft = None
            if _ft == 22:  # plane: dist is exact
                for _ax, _comp in enumerate((nx, ny, nz)):
                    if _comp > 0.999:
                        axis_gaps[_ax].append(dist)
            exps = [gap * (nx*nx + ny*ny) ** 0.5,
                    gap * (nx + ny), gap]
            exp = exps[mode if mode in (0,1,2) else 0]
            for _i in range(3):
                mode_err[_i] += abs(dist - exps[_i])
            mode_cnt += 1
        except Exception:
            pass
        max_dist = max(max_dist, dist)
        flag = ""
        if dist > exp + TOL:
            flag = "  <-- 超差报警"; bad += 1
        lw.WriteLine("面{0}: 距原图 {1:.4f} 期望 {2:.4f}{3}".format(
            idx+1, dist, exp, flag))
    try:
        orig.Unblank()
    except Exception:
        pass
    if max_dist <= TOL:
        lw.WriteLine("提示: 两图档一致, 没有进行缩放")
        try:
            ui.NXMessageBox.Show(
                "火花位检查",
                NXOpen.NXMessageBox.DialogType.Warning,
                "两图档一致, 没有进行缩放")
        except Exception:
            pass
    # XYZ gaps: exact axis-plane face pairs first
    # (bbox is untrimmed-surface based, inaccurate);
    # fallback: exact vertex extremes.
    def _median(_v):
        _v = sorted(_v); _n = len(_v)
        return _v[_n//2] if _n % 2 else (_v[_n//2-1]+_v[_n//2])/2.0
    def _verts(_body):
        _pts = []
        for _f in _body.GetFaces():
            for _e in _f.GetEdges():
                try:
                    for _v in _e.GetVertices():
                        _pts.append((float(_v.X), float(_v.Y),
                                     float(_v.Z)))
                except Exception:
                    pass
        return _pts
    _po, _ps = _verts(orig), _verts(scaled)
    _gaps = []
    for _ax in range(3):
        _moved = [_v for _v in axis_gaps[_ax] if _v > TOL]
        if _moved:
            _gaps.append(_median(_moved))
            lw.WriteLine("{0}间隙: 轴向平面实测 {1} 处".format(
                "XYZ"[_ax], len(_moved)))
        elif _po and _ps:
            _lo = min(_p[_ax] for _p in _po)
            _hi = max(_p[_ax] for _p in _po)
            _ls = min(_p[_ax] for _p in _ps)
            _hs = max(_p[_ax] for _p in _ps)
            _gaps.append(((_ls-_lo)+(_hi-_hs))/2.0)
            lw.WriteLine("{0}间隙: 顶点极值实测".format("XYZ"[_ax]))
        else:
            _gaps.append(0.0)
    gx, gy, gz = _gaps
    if gz > gap * 0.5:
        inferred = "球形"
    elif r_diffs:
        _rd = sorted(r_diffs)[len(r_diffs)//2]
        lw.WriteLine("侧边R半径差中位数 {0:.4f}".format(_rd))
        inferred = "圆形" if _rd > gap * 0.5 else "方形"
    elif mode_cnt:
        inferred = "圆形" if mode_err[0] <= mode_err[1] else "方形"
    else:
        inferred = mode_name
    summary = ("X间隙 {0:.4f}\nY间隙 {1:.4f}\nZ间隙 {2:.4f}\n"
               "缩放模式: {3} (选择: {4})\n超差面: {5} 个").format(
                   gx, gy, gz, inferred, mode_name, bad)
    lw.WriteLine(summary)
    try:
        ui.NXMessageBox.Show(
            "火花位检查结果",
            NXOpen.NXMessageBox.DialogType.Information, summary)
    except Exception:
        pass
    for _b in (orig, scaled):
        try:
            _b.Unhighlight()
        except Exception:
            pass
    lw.WriteLine("完成: 超差面 {0} 个".format(bad))

if __name__ == "__main__":
    main()
