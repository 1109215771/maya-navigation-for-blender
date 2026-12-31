"""视图导航操作、导航键位、偏好设置和顶栏界面。"""

from time import monotonic

import bpy


# Blender 的编辑器菜单分类不对 Python 暴露，使用对应的编辑器键位映射。
_PAN_2D_KEYMAPS = (
    ("Image", "IMAGE_EDITOR", "image.view_pan"),
    ("Node Editor", "NODE_EDITOR", "view2d.pan"),
    ("Sequencer", "SEQUENCE_EDITOR", "view2d.pan"),
    ("Preview", "SEQUENCE_EDITOR", "view2d.pan"),
    ("Clip Editor", "CLIP_EDITOR", "clip.view_pan"),
    ("Dopesheet", "DOPESHEET_EDITOR", "view2d.pan"),
    ("Graph Editor", "GRAPH_EDITOR", "view2d.pan"),
    ("NLA Editor", "NLA_EDITOR", "view2d.pan"),
)
_CANVAS_KEYMAPS = {space: name for name, space, _ in _PAN_2D_KEYMAPS if name != 'Preview'}
_PANEL_REGIONS = {'UI', 'TOOLS', 'TOOL_PROPS', 'NAVIGATION_BAR', 'ASSET_SHELF'}
# Only needed to replay a click after the shared View2D handler saw the press.
_LIST_CLICK_KEYMAPS = {
    'OUTLINER': ('Outliner',),
    'PROPERTIES': ('Property Editor',),
    'PREFERENCES': ('Preferences',),
    'FILE_BROWSER': ('File Browser', 'File Browser Main'),
    'SPREADSHEET': ('Spreadsheet Generic',),
    'INFO': ('Info',),
    'CONSOLE': ('Console',),
}
_VIEW3D_MODE_KEYMAPS = {
    'OBJECT': 'Object Mode',
    'EDIT_MESH': 'Mesh',
    'EDIT_CURVE': 'Curve',
    'EDIT_SURFACE': 'Curve',
    'EDIT_CURVES': 'Curves',
    'EDIT_TEXT': 'Font',
    'EDIT_ARMATURE': 'Armature',
    'EDIT_METABALL': 'Metaball',
    'EDIT_LATTICE': 'Lattice',
    'EDIT_POINTCLOUD': 'Point Cloud',
    'POSE': 'Pose',
    'SCULPT': 'Sculpt',
    'SCULPT_CURVES': 'Sculpt Curves',
    'PAINT_WEIGHT': 'Weight Paint',
    'PAINT_VERTEX': 'Vertex Paint',
    'PAINT_TEXTURE': 'Image Paint',
    'PARTICLE': 'Particle',
    'EDIT_GREASE_PENCIL': 'Grease Pencil Edit Mode',
    'PAINT_GREASE_PENCIL': 'Grease Pencil Draw Mode',
    'SCULPT_GREASE_PENCIL': 'Grease Pencil Sculpt Mode',
    'WEIGHT_GREASE_PENCIL': 'Grease Pencil Weight Paint',
    'VERTEX_GREASE_PENCIL': 'Grease Pencil Vertex Paint',
}
_PAINT_FACE_KEYMAP = 'Paint Face Mask (Weight, Vertex, Texture)'
_PAINT_VERTEX_KEYMAP = 'Paint Vertex Selection (Weight, Vertex)'
_VIEW3D_COMMON_KEYMAPS = ('Object Non-modal', '3D View Generic', '3D View')
_keymaps = []
_RIGHT_CLICK_DELAY = 0.25
_SHIFT_KEYS = {'LEFT_SHIFT', 'RIGHT_SHIFT'}
_ALT_KEYS = {'LEFT_ALT', 'RIGHT_ALT'}
_NAVIGATION_TYPES = (
    ('MAYA', "Maya", "使用 Maya 组中的设置", 0),
    ('ZBRUSH', "ZBrush", "使用 ZBrush 组中的设置", 1),
    ('CUSTOM', "混合", "同时使用两组设置。同一视图的 Alt＋右键以 ZBrush 设置为先", 2),
)
_MAYA_OPTIONS = (
    "alt_left_mouse_orbit",
    "maya_alt_left_pan_2d",
    "alt_middle_mouse_pan",
    "maya_alt_middle_pan_2d",
    "maya_alt_right_mouse",
    "maya_alt_right_release_3d",
    "maya_alt_right_2d",
    "maya_alt_right_release_2d",
    "ctrl_alt_middle_axis",
)
_ZBRUSH_OPTIONS = (
    "sculpt_right_mouse_orbit",
    "zbrush_right_pan_2d",
    "zbrush_alt_right_mouse",
    "zbrush_alt_right_release_3d",
    "zbrush_alt_right_2d",
    "zbrush_alt_right_release_2d",
    "zbrush_ctrl_axis_switch",
)


def _style_enabled(prefs, style):
    if prefs is None:
        return style == 'MAYA'
    return prefs.navigation_type in {style, 'CUSTOM'}


def _right_style(prefs, *, is_2d):
    if _style_enabled(prefs, 'ZBRUSH'):
        prop = 'zbrush_alt_right_2d' if is_2d else 'zbrush_alt_right_mouse'
        if getattr(prefs, prop):
            return 'ZBRUSH'
    if _style_enabled(prefs, 'MAYA'):
        prop = 'maya_alt_right_2d' if is_2d else 'maya_alt_right_mouse'
        if prefs is None or getattr(prefs, prop):
            return 'MAYA'
    return None


def _sync_keymaps(prefs, context):
    if not _keymaps:
        return
    enabled = {
        prop: _style_enabled(prefs, style) and (prefs is None or getattr(prefs, prop))
        for style, props in (('MAYA', _MAYA_OPTIONS), ('ZBRUSH', _ZBRUSH_OPTIONS))
        for prop in props
    }
    enabled['alt_right_3d'] = _right_style(prefs, is_2d=False) is not None
    enabled['alt_right_2d'] = _right_style(prefs, is_2d=True) is not None
    for _keymap, item, option in _keymaps:
        item.active = enabled[option]
    context.window_manager.keyconfigs.update()


class MAYANAV_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    navigation_type: bpy.props.EnumProperty(
        name="导航类型",
        items=_NAVIGATION_TYPES,
        default='MAYA',
        update=_sync_keymaps,
    )

    alt_left_mouse_orbit: bpy.props.BoolProperty(
        name="Alt＋左键拖动旋转 3D 视图",
        default=True,
        update=_sync_keymaps,
    )

    maya_alt_left_pan_2d: bpy.props.BoolProperty(
        name="Alt＋左键拖动平移 2D 视图",
        default=True,
        update=_sync_keymaps,
    )

    alt_middle_mouse_pan: bpy.props.BoolProperty(
        name="Alt＋中键拖动平移 3D 视图",
        default=True,
        update=_sync_keymaps,
    )

    maya_alt_middle_pan_2d: bpy.props.BoolProperty(
        name="Alt＋中键拖动平移 2D 视图",
        default=True,
        update=_sync_keymaps,
    )

    maya_alt_right_mouse: bpy.props.BoolProperty(
        name="Alt＋右键拖动缩放 3D 视图",
        default=True,
        update=_sync_keymaps,
    )

    maya_alt_right_release_3d: bpy.props.BoolProperty(
        name="保持右键，松开 Alt 转为平移 3D",
        default=True,
        update=_sync_keymaps,
    )

    maya_alt_right_2d: bpy.props.BoolProperty(
        name="Alt＋右键拖动缩放 2D 视图",
        default=True,
        update=_sync_keymaps,
    )

    maya_alt_right_release_2d: bpy.props.BoolProperty(
        name="保持右键，松开 Alt 转为平移 2D",
        default=True,
        update=_sync_keymaps,
    )

    ctrl_alt_middle_axis: bpy.props.BoolProperty(
        name="Alt＋Shift＋中键拖动切换正交视图",
        description="也可先按住 Alt＋中键，再按 Shift 并按方向拖动",
        default=True,
        update=_sync_keymaps,
    )

    sculpt_right_mouse_orbit: bpy.props.BoolProperty(
        name="右键拖动旋转 3D 视图",
        description="单击或按住约 0.25 秒不移动时，执行原右键操作",
        default=True,
        update=_sync_keymaps,
    )

    zbrush_right_pan_2d: bpy.props.BoolProperty(
        name="右键拖动平移 2D 视图",
        description="右键拖动平移时间轴、图像、大纲、属性等视图。单击执行原右键操作。大纲、属性等列表和面板只支持普通右键平移",
        default=False,
        update=_sync_keymaps,
    )

    zbrush_alt_right_mouse: bpy.props.BoolProperty(
        name="Alt＋右键拖动平移 3D 视图",
        default=True,
        update=_sync_keymaps,
    )

    zbrush_alt_right_release_3d: bpy.props.BoolProperty(
        name="保持右键，松开 Alt 转为缩放 3D",
        default=True,
        update=_sync_keymaps,
    )

    zbrush_alt_right_2d: bpy.props.BoolProperty(
        name="Alt＋右键拖动平移 2D 视图",
        default=True,
        update=_sync_keymaps,
    )

    zbrush_alt_right_release_2d: bpy.props.BoolProperty(
        name="保持右键，松开 Alt 转为缩放 2D",
        default=True,
        update=_sync_keymaps,
    )

    zbrush_ctrl_axis_switch: bpy.props.BoolProperty(
        name="Alt＋Shift＋右键拖动切换正交视图",
        description="也可在右键旋转时先按 Alt，再按 Shift，按方向拖动切换一次正交视图。松开 Shift 转为平移，松开 Alt 转为缩放",
        default=True,
        update=_sync_keymaps,
    )

    def draw(self, context):
        self.layout.prop(self, "navigation_type")
        for title, options in (
            ("Maya 风格", _MAYA_OPTIONS),
            ("ZBrush 风格", _ZBRUSH_OPTIONS),
        ):
            column = self.layout.box().column(align=True)
            column.label(text=title)
            for prop in options:
                column.prop(self, prop)


class MAYANAV_OT_switch_navigation_type(bpy.types.Operator):
    bl_idname = "maya_nav.switch_navigation_type"
    bl_label = "切换导航类型"
    bl_description = "在 Maya 和 ZBrush 导航预设之间切换"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        addon = context.preferences.addons.get(__package__)
        if addon is None:
            return {'CANCELLED'}

        prefs = addon.preferences
        prefs.navigation_type = 'ZBRUSH' if prefs.navigation_type == 'MAYA' else 'MAYA'
        context.preferences.is_dirty = True
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'PREFERENCES':
                    area.tag_redraw()
        return {'FINISHED'}


class MAYANAV_OT_right_mouse_orbit(bpy.types.Operator):
    bl_idname = "maya_nav.sculpt_right_mouse"
    bl_label = "Right Mouse Orbit"
    bl_options = {'INTERNAL'}

    start_orbit: bpy.props.BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        addon = context.preferences.addons.get(__package__)
        return (
            addon is not None
            and context.scene is not None
            and context.scene.maya_nav_enabled
            and addon.preferences.sculpt_right_mouse_orbit
            and context.area is not None
            and context.area.type == 'VIEW_3D'
            and context.region is not None
            and context.region.type == 'WINDOW'
            and bpy.ops.view3d.rotate.poll()
        )

    def invoke(self, context, event):
        if self.start_orbit:
            self._timer = None
            result = bpy.ops.view3d.rotate('INVOKE_DEFAULT')
            if 'RUNNING_MODAL' in result:
                # Watch modifiers ahead of the newly started native rotation.
                context.window_manager.modal_handler_add(self)
            return result

        self._origin = (event.mouse_x, event.mouse_y)
        inputs = context.preferences.inputs
        self._drag_threshold = (
            inputs.drag_threshold_tablet if event.is_tablet else inputs.drag_threshold_mouse
        )
        self._right_click_at = monotonic() + _RIGHT_CLICK_DELAY
        wm = context.window_manager
        self._timer = wm.event_timer_add(_RIGHT_CLICK_DELAY, window=context.window)
        wm.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if event.type == 'WINDOW_DEACTIVATE' or not self.poll(context):
            self.cancel(context)
            return {'CANCELLED', 'PASS_THROUGH'}

        if self.start_orbit:
            return self._modal_orbit(context, event)

        if event.type == 'RIGHTMOUSE' and event.value == 'RELEASE':
            self.cancel(context)
            if self._dragged(event):
                return {'FINISHED'}
            return self._invoke_right_click(context)

        if event.type in {'MOUSEMOVE', 'INBETWEEN_MOUSEMOVE'}:
            if not self._dragged(event):
                return {'RUNNING_MODAL'}
            self.cancel(context)
            bpy.ops.maya_nav.sculpt_right_mouse('INVOKE_DEFAULT', start_orbit=True)
            return {'FINISHED'}

        if event.type == 'TIMER' and monotonic() >= self._right_click_at:
            self.cancel(context)
            return self._invoke_right_click(context)

        if event.value in {'PRESS', 'RELEASE'}:
            self.cancel(context)
            return {'CANCELLED', 'PASS_THROUGH'}

        return {'PASS_THROUGH'}

    def _modal_orbit(self, context, event):
        if event.value == 'RELEASE' and event.type == 'RIGHTMOUSE':
            return {'FINISHED', 'PASS_THROUGH'}
        if event.value == 'PRESS':
            if event.type == 'ESC':
                return {'CANCELLED', 'PASS_THROUGH'}
            if event.type in _SHIFT_KEYS and event.alt and event.shift:
                # Alt alone still reaches Blender's native axis snapping.
                result = bpy.ops.maya_nav.zoom_or_pan('INVOKE_DEFAULT')
                if 'RUNNING_MODAL' in result:
                    _pass_native_action(context, 'View3D Rotate Modal', 'CONFIRM', event)
                    return {'FINISHED', 'PASS_THROUGH'}
        return {'PASS_THROUGH'}

    def _dragged(self, event):
        start_x, start_y = self._origin
        return max(abs(event.mouse_x - start_x), abs(event.mouse_y - start_y)) > self._drag_threshold

    def cancel(self, context):
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None

    @classmethod
    def _invoke_right_click(cls, context):
        # Use the active preset and user overrides, in viewport handler order.
        mode = context.mode
        names = []
        if mode in {'PAINT_WEIGHT', 'PAINT_VERTEX', 'PAINT_TEXTURE'}:
            mesh = context.active_object.data
            if mesh.use_paint_mask:
                names.append(_PAINT_FACE_KEYMAP)
            if mode != 'PAINT_TEXTURE' and mesh.use_paint_mask_vertex:
                names.append(_PAINT_VERTEX_KEYMAP)
        if bpy.ops.paintcurve.select.poll():
            names.append('Paint Curve')
        mode_keymap = _VIEW3D_MODE_KEYMAPS.get(mode)
        if mode_keymap:
            names.append(mode_keymap)
        names.extend(_VIEW3D_COMMON_KEYMAPS)

        return _invoke_right_click(context, names, excluded={
            'brush.stencil_control', 'paint.grab_clone', 'paintcurve.slide',
        })


def _invoke_right_click(context, names, excluded=()):
    keymaps = context.window_manager.keyconfigs.user.keymaps
    for name in names:
        keymap = keymaps.get(name)
        if keymap is None:
            continue
        for item in keymap.keymap_items:
            modifiers = (item.shift, item.ctrl, item.alt, item.oskey, getattr(item, 'hyper', 0))
            if (
                not item.active
                or item.type != 'RIGHTMOUSE'
                or item.value not in {'PRESS', 'CLICK', 'ANY'}
                or item.key_modifier != 'NONE'
                or (not item.any and 1 in modifiers)
                or item.idname.startswith('maya_nav.')
                or item.idname in excluded
            ):
                continue

            group, operator_name = item.idname.split('.', 1)
            operator = getattr(getattr(bpy.ops, group), operator_name)
            try:
                allowed = operator.poll()
            except AttributeError:
                continue
            if allowed:
                properties = item.properties
                arguments = {key: getattr(properties, key) for key in properties.keys()}
                result = operator('INVOKE_DEFAULT', **arguments)
                # File selection can pass the same click on to the menu.
                if item.idname == 'file.select' and 'PASS_THROUGH' in result:
                    continue
                if result & {'FINISHED', 'RUNNING_MODAL', 'INTERFACE'}:
                    return {'FINISHED'}
    return {'FINISHED', 'PASS_THROUGH'}


def _right_click_2d(context, keymap):
    if keymap == 'UV Editor':
        return _invoke_right_click(context, ('UV Editor', 'Image', 'Image Generic', 'View2D'))
    if keymap == 'Image Paint':
        # Clone and stencil operations need a fresh press and drag.
        return _invoke_right_click(
            context, ('Image Paint', 'Image', 'Image Generic', 'View2D'),
            excluded={'paint.grab_clone', 'brush.stencil_control'},
        )
    if keymap not in {'View2D', 'View2D Buttons List'}:
        return _invoke_right_click(context, (keymap, 'View2D'))

    space = context.area.type
    region = context.region.type
    if region in _PANEL_REGIONS:
        names = ()
    elif region == 'CHANNELS':
        if space == 'SEQUENCE_EDITOR':
            names = ('Sequencer Channels',)
        elif space == 'NLA_EDITOR':
            names = ('NLA Tracks', 'Animation Channels')
        elif space in {'GRAPH_EDITOR', 'DOPESHEET_EDITOR'}:
            names = ('Animation Channels',)
        else:
            names = ()
    elif region == 'PREVIEW':
        names = ('Preview',)
    elif space in _CANVAS_KEYMAPS:
        names = (_CANVAS_KEYMAPS[space],)
    else:
        names = _LIST_CLICK_KEYMAPS.get(space, ())
    return _invoke_right_click(context, (*names, keymap))


class MAYANAV_OT_navigate_2d(bpy.types.Operator):
    bl_idname = "maya_nav.navigate_2d"
    bl_label = "平移或缩放 2D 视图"
    bl_options = {'INTERNAL', 'BLOCKING'}

    click_keymap: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        return (
            context.scene is not None and context.scene.maya_nav_enabled
            and context.area is not None and context.region is not None
            and (context.region.type in _PANEL_REGIONS or (
                context.area.type != 'VIEW_3D' and context.region.type in {'WINDOW', 'PREVIEW', 'CHANNELS'}
            ))
        )

    def invoke(self, context, event):
        addon = context.preferences.addons.get(__package__)
        prefs = addon.preferences if addon else None
        self._threshold = None
        if self.click_keymap:
            if not _style_enabled(prefs, 'ZBRUSH') or not prefs.zbrush_right_pan_2d:
                return {'PASS_THROUGH'}
            inputs = context.preferences.inputs
            self._threshold = inputs.drag_threshold_tablet if event.is_tablet else inputs.drag_threshold_mouse
            self._pan = True
            self._switch_on_release = False
        else:
            # The shared View2D keymap also runs in list editors.
            if context.area.type not in _CANVAS_KEYMAPS or context.region.type not in {'WINDOW', 'PREVIEW'}:
                return {'PASS_THROUGH'}
            style = _right_style(prefs, is_2d=True)
            if style is None:
                return {'PASS_THROUGH'}
            self._pan = style == 'ZBRUSH'
            prop = 'zbrush_alt_right_release_2d' if self._pan else 'maya_alt_right_release_2d'
            self._switch_on_release = prefs is None or getattr(prefs, prop)

        self._image = context.area.type == 'IMAGE_EDITOR' and context.region.type == 'WINDOW'
        self._clip = (context.area.type == 'CLIP_EDITOR' and context.region.type == 'WINDOW'
                      and context.space_data.view == 'CLIP')
        if self._image or self._clip:
            ops = bpy.ops.image if self._image else bpy.ops.clip
            if not ops.view_pan.poll() or (not self.click_keymap and not ops.view_zoom.poll()):
                return {'PASS_THROUGH'}
        elif not bpy.ops.view2d.pan.poll() or (not self.click_keymap and not bpy.ops.view2d.zoom.poll()):
            return {'PASS_THROUGH'}

        self._last = event.mouse_x, event.mouse_y
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if event.type == 'RIGHTMOUSE' and event.value == 'RELEASE':
            if self._threshold is not None:
                return _right_click_2d(context, self.click_keymap)
            return {'FINISHED'}
        if event.type in {'WINDOW_DEACTIVATE', 'ESC'} or not self.poll(context):
            return {'CANCELLED', 'PASS_THROUGH'}

        moving = event.type == 'MOUSEMOVE'
        alt_up = event.type in {'LEFT_ALT', 'RIGHT_ALT'} and event.value == 'RELEASE'
        if self._switch_on_release and not event.alt and (alt_up or moving):
            self._pan = not self._pan
            self._switch_on_release = False
            if alt_up:
                self._last = event.mouse_x, event.mouse_y
        if not moving:
            return {'PASS_THROUGH'} if event.type.startswith('TIMER') else {'RUNNING_MODAL'}

        x, y = self._last
        dx, dy = event.mouse_x - x, event.mouse_y - y
        if self._threshold is not None:
            if max(abs(dx), abs(dy)) <= self._threshold:
                return {'RUNNING_MODAL'}
            self._threshold = None
        self._last = event.mouse_x, event.mouse_y
        if self._pan:
            if self._image:
                zx, zy = context.space_data.zoom
                if zx and zy:
                    bpy.ops.image.view_pan(offset=(-dx / zx, -dy / zy))
            elif self._clip:
                zoom = getattr(context.space_data, 'zoom_percentage', 100) / 100
                if zoom:
                    bpy.ops.clip.view_pan(offset=(-dx / zoom, -dy / zoom))
            else:
                bpy.ops.view2d.pan(deltax=-dx, deltay=-dy)
        else:
            self._zoom(context, dx, dy)
        return {'RUNNING_MODAL'}

    def _zoom(self, context, dx, dy):
        region = context.region
        inputs = context.preferences.inputs
        # In the F-Curve canvas, mouse movement controls the two axes independently.
        if context.area.ui_type != 'FCURVES' or region.type != 'WINDOW':
            dx = dy = dx if inputs.view_zoom_axis == 'HORIZONTAL' else dy
        if not (dx or dy):
            return
        if inputs.invert_mouse_zoom:
            dx, dy = -dx, -dy
        factor_x, factor_y = (2 ** (max(-300, min(300, delta)) / 150) for delta in (dx, dy))
        if self._image or self._clip:
            ops = bpy.ops.image if self._image else bpy.ops.clip
            ops.view_zoom(factor=factor_x, use_cursor_init=False)
            return
        # View2D takes the amount to trim from each edge in view units.
        # Blender enforces the editor's axis locks (e.g. timeline height).
        view = region.view2d
        x0, y0 = view.region_to_view(0, 0)
        x1, y1 = view.region_to_view(region.width, region.height)
        bpy.ops.view2d.zoom(
            deltax=(x1 - x0) * (1 - 1 / factor_x) * 0.5,
            deltay=(y1 - y0) * (1 - 1 / factor_y) * 0.5,
            use_cursor_init=False,
        )


class MAYANAV_OT_zoom_or_pan(bpy.types.Operator):
    bl_idname = "maya_nav.zoom_or_pan"
    bl_label = "Zoom or Pan 3D View"
    bl_options = {'INTERNAL'}

    # A fresh wrapper is needed when resuming native navigation: its modal
    # handler must be added after the new native handler.
    resume_mode: bpy.props.EnumProperty(
        items=(('START', "Start", ""), ('PAN', "Pan", ""), ('ZOOM', "Zoom", "")),
        default='START',
        options={'HIDDEN', 'SKIP_SAVE'},
    )
    middle_mouse_stage: bpy.props.EnumProperty(
        items=(('NONE', "Right Mouse", ""), ('WAIT', "Middle Mouse Press", ""),
               ('DRAG', "Middle Mouse Drag", "")),
        default='NONE',
        options={'HIDDEN', 'SKIP_SAVE'},
    )
    axis_switched: bpy.props.BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        return (
            context.scene is not None
            and context.scene.maya_nav_enabled
            and context.area is not None and context.area.type == 'VIEW_3D'
            and context.region is not None and context.region.type == 'WINDOW'
            and bpy.ops.view3d.zoom.poll()
        )

    def invoke(self, context, event):
        addon = context.preferences.addons.get(__package__)
        prefs = addon.preferences if addon else None
        middle_mouse = self.middle_mouse_stage != 'NONE'
        self._button = 'MIDDLEMOUSE' if middle_mouse else 'RIGHTMOUSE'
        self._waiting = self.middle_mouse_stage == 'WAIT'
        style = _right_style(prefs, is_2d=False)
        self._zbrush_style = not middle_mouse and (self.resume_mode != 'START' or style == 'ZBRUSH')
        prop = 'zbrush_alt_right_release_3d' if self._zbrush_style else 'maya_alt_right_release_3d'
        self._switch_on_release = not middle_mouse and (
            self.resume_mode != 'START' or prefs is None or getattr(prefs, prop)
        )
        self._axis_origin = None
        self._axis_switched = self.axis_switched
        if middle_mouse:
            self._axis_enabled = _style_enabled(prefs, 'MAYA') and (prefs is None or prefs.ctrl_alt_middle_axis)
        else:
            self._axis_enabled = _style_enabled(prefs, 'ZBRUSH') and prefs.zbrush_ctrl_axis_switch
        self._can_resume_middle_pan = not middle_mouse or prefs is None or prefs.alt_middle_mouse_pan

        if self.resume_mode == 'START' and not middle_mouse and event.alt and event.shift:
            if not self._axis_enabled:
                return {'PASS_THROUGH'}
            self._start_axis(event)
            context.window_manager.modal_handler_add(self)
            return {'RUNNING_MODAL'}
        if self._waiting:
            # Leave the native Alt+MMB click and the impending drag in place.
            context.window_manager.modal_handler_add(self)
            return {'RUNNING_MODAL', 'PASS_THROUGH'}
        if self.resume_mode == 'START' and not middle_mouse and style is None:
            return {'PASS_THROUGH'}
        self._mode = (
            self.resume_mode if self.resume_mode != 'START'
            else ('PAN' if middle_mouse or self._zbrush_style else 'ZOOM')
        )
        self._switched = self.resume_mode == 'ZOOM' and self._zbrush_style
        self._needs_confirm = self.resume_mode != 'START'
        operator = bpy.ops.view3d.move if self._mode == 'PAN' else bpy.ops.view3d.zoom
        result = operator('INVOKE_DEFAULT')
        if 'RUNNING_MODAL' not in result:
            return result

        # Add this handler after the native one so it sees each release first.
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if self._axis_origin is not None:
            return self._modal_axis_switch(context, event)

        if event.type == self._button and event.value == 'RELEASE':
            if self._waiting:
                return {'CANCELLED', 'PASS_THROUGH'}
            if self._needs_confirm:
                # A resumed native operator was invoked by a modifier release.
                _pass_native_action(context, self._native_keymap_name(), 'CONFIRM', event)
            return {'FINISHED', 'PASS_THROUGH'}

        if event.type == 'WINDOW_DEACTIVATE' or (event.type == 'ESC' and event.value == 'PRESS'):
            return {'FINISHED', 'PASS_THROUGH'}

        if (
            self._axis_enabled and not self._axis_switched
            and (self._waiting or (
                self._mode == 'PAN' and (self._button == 'MIDDLEMOUSE' or self._zbrush_style)
            ))
            and event.alt and event.type in _SHIFT_KEYS and event.value == 'PRESS'
        ):
            self._start_axis(event)
            if self._waiting:
                self._waiting = False
                return {'RUNNING_MODAL'}
            # End the native pan at its current position before handling the drag.
            _pass_native_action(context, self._native_keymap_name(), 'CONFIRM', event)
            return {'PASS_THROUGH'}

        if self._waiting:
            if (
                (event.type == self._button and event.value == 'CLICK_DRAG')
                or (event.type in _ALT_KEYS and event.value == 'RELEASE' and not event.alt)
            ):
                return {'CANCELLED', 'PASS_THROUGH'}
            return {'PASS_THROUGH'}

        if (
            self._switch_on_release and not self._switched
            and event.type in _ALT_KEYS
            and event.value == 'RELEASE'
            and not event.alt
        ):
            if self._zbrush_style:
                _pass_native_action(context, 'View3D Move Modal', 'SWITCH_TO_ZOOM', event)
                self._mode = 'ZOOM'
            else:
                _pass_native_action(context, 'View3D Zoom Modal', 'SWITCH_TO_MOVE', event)
                self._mode = 'PAN'
            self._switched = True
            self._needs_confirm = True

        # PASS_THROUGH alone lets the next modal handler receive the event.
        return {'PASS_THROUGH'}

    def _native_keymap_name(self):
        return 'View3D Move Modal' if self._mode == 'PAN' else 'View3D Zoom Modal'

    def _start_axis(self, event):
        self._axis_origin = event.mouse_x, event.mouse_y

    def _modal_axis_switch(self, context, event):
        if event.type == self._button and event.value == 'RELEASE':
            return {'FINISHED'}
        if event.type == 'WINDOW_DEACTIVATE' or (event.type == 'ESC' and event.value == 'PRESS'):
            return {'CANCELLED', 'PASS_THROUGH'}

        if not self.poll(context):
            return {'FINISHED', 'PASS_THROUGH'}

        # Releasing Shift resumes panning with the current mouse button held.
        # Releasing Alt still switches to zoom for the ZBrush gesture.
        if event.type.startswith('TIMER'):
            return {'PASS_THROUGH'}

        is_drag = event.type in {'MOUSEMOVE', 'INBETWEEN_MOUSEMOVE'}
        is_modifier_release = (
            event.type in _ALT_KEYS | _SHIFT_KEYS
            and event.value == 'RELEASE'
        )
        if (is_modifier_release or is_drag) and (not event.alt or not event.shift):
            if self._can_resume_middle_pan:
                middle_mouse = self._button == 'MIDDLEMOUSE'
                mode = 'PAN' if middle_mouse or event.alt else 'ZOOM'
                bpy.ops.maya_nav.zoom_or_pan(
                    'INVOKE_DEFAULT', resume_mode=mode,
                    middle_mouse_stage='DRAG' if middle_mouse else 'NONE',
                    axis_switched=self._axis_switched,
                )
            return {'FINISHED'}

        # Only a new mouse press arms another switch, even after smooth view ends.
        if is_drag and not self._axis_switched:
            start_x, start_y = self._axis_origin
            dx, dy = event.mouse_x - start_x, event.mouse_y - start_y
            inputs = context.preferences.inputs
            threshold = max(1, (
                inputs.drag_threshold_tablet if event.is_tablet else inputs.drag_threshold_mouse
            ))
            if max(abs(dx), abs(dy)) >= threshold and bpy.ops.view3d.view_axis.poll():
                # The same direction/relative-axis mapping as native Alt+MMB.
                if abs(dx) >= abs(dy):
                    axis = 'RIGHT' if dx > 0 else 'LEFT'
                else:
                    axis = 'TOP' if dy > 0 else 'BOTTOM'
                result = bpy.ops.view3d.view_axis('INVOKE_DEFAULT', type=axis, relative=True)
                if 'FINISHED' in result:
                    self._axis_switched = True

        # Do not let the mouse continue to pan or trigger unrelated shortcuts.
        # Timers must still reach Blender (e.g. smooth view animation).
        return {'RUNNING_MODAL'}


def _pass_native_action(context, keymap_name, action, event):
    # Native modal maps are shared. Add the rule for this event dispatch only,
    # in the built-in layer so it does not become a saved user shortcut.
    keyconfigs = context.window_manager.keyconfigs
    keymap = keyconfigs.default.keymaps[keymap_name]
    item = keymap.keymap_items.new_modal(action, event.type, event.value, any=True)
    keyconfigs.update()

    def remove_rule():
        keymap.keymap_items.remove(item)
        keyconfigs.update()

    bpy.app.timers.register(remove_rule)


def _remove_keymaps():
    for keymap, item, _option in _keymaps:
        keymap.keymap_items.remove(item)
    _keymaps.clear()


def set_enabled(enabled):
    keyconfigs = bpy.context.window_manager.keyconfigs
    # Removing entries also removes them from Blender's merged user keymap.
    # Never leave native-operator shortcuts installed while the switch is off.
    _remove_keymaps()
    if enabled and keyconfigs.addon:
        _register_keymaps(keyconfigs.addon)
        addon = bpy.context.preferences.addons.get(__package__)
        _sync_keymaps(addon.preferences if addon else None, bpy.context)
    else:
        keyconfigs.update()


def update_enabled(scene, context):
    if scene.maya_nav_enabled:
        context.preferences.inputs.view_zoom_axis = 'HORIZONTAL'
    set_enabled(scene.maya_nav_enabled)


def draw_nav_button(self, context):
    if context.region and context.region.alignment == 'RIGHT':
        return

    layout = self.layout
    scene = context.scene

    # 只在工作区列表一侧显示，避免在 View Layer 一侧重复显示。
    row = layout.row(align=True)
    row.prop(scene, "maya_nav_enabled", text="Viewport Nav", toggle=True)
    addon = context.preferences.addons.get(__package__)
    if addon is not None:
        label = next(label for style, label, _description, _value in _NAVIGATION_TYPES
                     if style == addon.preferences.navigation_type)
        row.operator(
            MAYANAV_OT_switch_navigation_type.bl_idname,
            text=label,
            icon='ARROW_LEFTRIGHT',
        )


_CLASSES = (
    MAYANAV_Preferences,
    MAYANAV_OT_switch_navigation_type,
    MAYANAV_OT_right_mouse_orbit,
    MAYANAV_OT_navigate_2d,
    MAYANAV_OT_zoom_or_pan,
)


def _bind(keymap, operator, button, value, option, **modifiers):
    item = keymap.keymap_items.new(operator, button, value, **modifiers)
    _keymaps.append((keymap, item, option))
    return item


def _bind_right_pan(keymap):
    item = _bind(keymap, MAYANAV_OT_navigate_2d.bl_idname, 'RIGHTMOUSE', 'PRESS',
                 'zbrush_right_pan_2d', head=True)
    item.properties.click_keymap = keymap.name


def _register_keymaps(kc):
    # Mode maps can handle right click before the general viewport map.
    keymap_names = dict.fromkeys((
        _PAINT_FACE_KEYMAP, _PAINT_VERTEX_KEYMAP, 'Paint Curve',
        *_VIEW3D_MODE_KEYMAPS.values(), *_VIEW3D_COMMON_KEYMAPS,
    ))
    for name in keymap_names:
        space_type = 'VIEW_3D' if name in {'3D View', '3D View Generic'} else 'EMPTY'
        keymap = kc.keymaps.new(name=name, space_type=space_type, region_type='WINDOW')
        _bind(keymap, MAYANAV_OT_right_mouse_orbit.bl_idname, 'RIGHTMOUSE', 'PRESS',
              'sculpt_right_mouse_orbit', head=True)

    view = kc.keymaps['3D View']
    _bind(view, 'view3d.rotate', 'LEFTMOUSE', 'CLICK_DRAG', 'alt_left_mouse_orbit', alt=True)
    middle_watch = _bind(view, MAYANAV_OT_zoom_or_pan.bl_idname, 'MIDDLEMOUSE', 'PRESS',
                         'ctrl_alt_middle_axis', alt=True)
    middle_watch.properties.middle_mouse_stage = 'WAIT'
    middle_pan = _bind(view, MAYANAV_OT_zoom_or_pan.bl_idname, 'MIDDLEMOUSE', 'CLICK_DRAG',
                       'alt_middle_mouse_pan', alt=True)
    middle_pan.properties.middle_mouse_stage = 'DRAG'
    _bind(view, MAYANAV_OT_zoom_or_pan.bl_idname, 'RIGHTMOUSE', 'PRESS',
          'alt_right_3d', alt=True, head=True)

    for name, space_type, pan in _PAN_2D_KEYMAPS:
        keymap = kc.keymaps.new(name=name, space_type=space_type, region_type='WINDOW')
        _bind(keymap, pan, 'LEFTMOUSE', 'CLICK_DRAG', 'maya_alt_left_pan_2d', alt=True)
        # These regions don't always install the shared View2D handlers.
        if name in {'Image', 'Clip Editor', 'Preview'}:
            _bind_right_pan(keymap)

    for name, space_type in (
        # In mesh edit mode the UV context menu consumes RMB before Image.
        ('UV Editor', 'EMPTY'),
        ('View2D', 'EMPTY'),
        ('View2D Buttons List', 'EMPTY'),
        ('Sequencer Channels', 'SEQUENCE_EDITOR'),
    ):
        _bind_right_pan(kc.keymaps.new(name=name, space_type=space_type, region_type='WINDOW'))

    # The paint-mode map handles RMB before the Image editor map. The 2D
    # operator's poll leaves the shared 3D texture-paint handler alone.
    _bind_right_pan(kc.keymaps['Image Paint'])

    # Use the native image and clip operators in their own editors.
    for name, space_type, pan in (
        ('View2D', 'EMPTY', 'view2d.pan'),
        ('Image', 'IMAGE_EDITOR', 'image.view_pan'),
        ('Clip Editor', 'CLIP_EDITOR', 'clip.view_pan'),
        ('Node Editor', 'NODE_EDITOR', 'view2d.pan'),
    ):
        keymap = kc.keymaps.new(name=name, space_type=space_type, region_type='WINDOW')
        # The compositor's native backdrop move starts on Alt+MMB press.
        # Handle the same event ahead of it while Maya 2D panning is enabled.
        is_node_editor = space_type == 'NODE_EDITOR'
        _bind(keymap, pan, 'MIDDLEMOUSE', 'PRESS' if is_node_editor else 'CLICK_DRAG',
              'maya_alt_middle_pan_2d', alt=True, head=is_node_editor)
        _bind(keymap, MAYANAV_OT_navigate_2d.bl_idname, 'RIGHTMOUSE', 'PRESS',
              'alt_right_2d', alt=True, head=True)

    for name in ('3D View', 'Sculpt', 'Vertex Paint', 'Image Paint', 'Grease Pencil Draw Mode'):
        _bind(kc.keymaps[name], MAYANAV_OT_zoom_or_pan.bl_idname, 'RIGHTMOUSE', 'PRESS',
              'zbrush_ctrl_axis_switch', alt=True, shift=True, head=True)
    for direction, axis in (
        ('NORTH', 'TOP'), ('SOUTH', 'BOTTOM'), ('EAST', 'RIGHT'), ('WEST', 'LEFT'),
    ):
        item = _bind(view, 'view3d.view_axis', 'MIDDLEMOUSE', 'CLICK_DRAG',
                     'ctrl_alt_middle_axis', alt=True, shift=True)
        item.direction = direction
        item.properties.type = axis
        item.properties.relative = True


def _migrate_preferences(prefs):
    if prefs.is_property_set("navigation_type"):
        return

    # Before 1.6 the style was inferred from the combined checkbox values.
    legacy_zbrush = prefs.is_property_set("zbrush_alt_right_mouse") and prefs.zbrush_alt_right_mouse
    defaults = {
        "alt_left_mouse_orbit": True,
        "alt_middle_mouse_pan": True,
        "maya_alt_right_mouse": not legacy_zbrush,
        "ctrl_alt_middle_axis": not legacy_zbrush,
        "sculpt_right_mouse_orbit": False,
        "zbrush_alt_right_mouse": legacy_zbrush,
        "zbrush_ctrl_axis_switch": legacy_zbrush,
    }
    legacy = {key: getattr(prefs, key) if prefs.is_property_set(key) else default
              for key, default in defaults.items()}
    maya_keys = tuple(key for key in legacy if key in _MAYA_OPTIONS)
    zbrush_keys = tuple(key for key in legacy if key in _ZBRUSH_OPTIONS)
    maya_count = sum(legacy[key] for key in maya_keys)
    zbrush_count = sum(legacy[key] for key in zbrush_keys)
    if maya_count == len(maya_keys) and not zbrush_count:
        prefs.navigation_type = 'MAYA'
    elif zbrush_count == len(zbrush_keys) and not maya_count:
        prefs.navigation_type = 'ZBRUSH'
    else:
        prefs.navigation_type = 'CUSTOM'

    # Restore defaults in an inactive group. Copy previous choices to the
    # corresponding 2D gesture when the group was active before migration.
    for style, keys in (('MAYA', maya_keys), ('ZBRUSH', zbrush_keys)):
        for key in keys:
            setattr(prefs, key, legacy[key] if _style_enabled(prefs, style) else True)
    prefs.maya_alt_left_pan_2d = prefs.alt_left_mouse_orbit
    prefs.maya_alt_middle_pan_2d = prefs.alt_middle_mouse_pan
    prefs.maya_alt_right_2d = prefs.maya_alt_right_mouse
    prefs.zbrush_alt_right_2d = prefs.zbrush_alt_right_mouse


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    addon = bpy.context.preferences.addons.get(__package__)
    if addon is not None:
        _migrate_preferences(addon.preferences)
    bpy.types.TOPBAR_HT_upper_bar.append(draw_nav_button)


def unregister():
    try:
        bpy.types.TOPBAR_HT_upper_bar.remove(draw_nav_button)
    except (ValueError, RuntimeError):
        pass

    set_enabled(False)

    for cls in reversed(_CLASSES):
        if cls.is_registered:
            bpy.utils.unregister_class(cls)
