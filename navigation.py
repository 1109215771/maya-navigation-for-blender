"""视图导航操作、导航键位、偏好设置和顶栏界面。"""

from time import monotonic

import bpy


# Blender 的编辑器菜单分类不对 Python 暴露，使用对应的编辑器键位映射。
_GENERAL_ALT_LEFT = (
    ("3D View", "VIEW_3D", "view3d.rotate"),
    ("Image", "IMAGE_EDITOR", "image.view_pan"),
    ("Node Editor", "NODE_EDITOR", "view2d.pan"),
    ("Sequencer", "SEQUENCE_EDITOR", "view2d.pan"),
    ("Preview", "SEQUENCE_EDITOR", "view2d.pan"),
    ("Clip Editor", "CLIP_EDITOR", "clip.view_pan"),
)
_ANIMATION_ALT_LEFT = (
    ("Dopesheet", "DOPESHEET_EDITOR", "view2d.pan"),
    ("Graph Editor", "GRAPH_EDITOR", "view2d.pan"),
    ("NLA Editor", "NLA_EDITOR", "view2d.pan"),
)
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
_alt_left_keymaps = []
_alt_middle_pan_keymaps = []
_alt_right_mouse_keymaps = []
_axis_keymaps = []
_right_mouse_orbit_keymaps = []
_RIGHT_CLICK_DELAY = 0.25
_NAVIGATION_PRESETS = (
    (False, True, False, True, True, False, True),  # Maya
    (True, False, True, False, False, True, False),  # ZBrush
)
_NAVIGATION_TYPES = (
    ('MAYA', "Maya", "应用 Maya 导航预设", 0),
    ('ZBRUSH', "ZBrush", "应用 ZBrush 导航预设", 1),
)
_NAVIGATION_TYPES_WITH_CUSTOM = _NAVIGATION_TYPES + (
    ('CUSTOM', "自定义", "当前勾选项与预设不同", 2),
)


def _get_navigation_type(self):
    settings = (
        self.sculpt_right_mouse_orbit,
        self.maya_alt_right_mouse,
        self.zbrush_alt_right_mouse,
        self.alt_middle_mouse_pan,
        self.alt_left_mouse_orbit,
        self.zbrush_ctrl_axis_switch,
        self.ctrl_alt_middle_axis,
    )
    try:
        return _NAVIGATION_PRESETS.index(settings)
    except ValueError:
        return len(_NAVIGATION_PRESETS)


def _set_navigation_type(self, value):
    if value < len(_NAVIGATION_PRESETS):
        (
            self.sculpt_right_mouse_orbit,
            self.maya_alt_right_mouse,
            self.zbrush_alt_right_mouse,
            self.alt_middle_mouse_pan,
            self.alt_left_mouse_orbit,
            self.zbrush_ctrl_axis_switch,
            self.ctrl_alt_middle_axis,
        ) = _NAVIGATION_PRESETS[value]


def _navigation_type_items(self, context):
    if _get_navigation_type(self) == len(_NAVIGATION_PRESETS):
        return _NAVIGATION_TYPES_WITH_CUSTOM
    return _NAVIGATION_TYPES


def _set_alt_left_active(navigation_enabled):
    addon = bpy.context.preferences.addons.get(__package__)
    orbit_enabled = navigation_enabled and (addon is None or addon.preferences.alt_left_mouse_orbit)
    for _keymap, item in _alt_left_keymaps:
        item.active = orbit_enabled if item.idname == 'view3d.rotate' else navigation_enabled


def _update_alt_left_orbit(self, context):
    scene = context.scene
    _set_alt_left_active(scene is None or scene.maya_nav_enabled)


def _set_alt_middle_pan_active(maya_nav_enabled):
    addon = bpy.context.preferences.addons.get(__package__)
    active = maya_nav_enabled and (addon is None or addon.preferences.alt_middle_mouse_pan)
    for _keymap, item in _alt_middle_pan_keymaps:
        item.active = active


def _update_alt_middle_pan(self, context):
    scene = context.scene
    _set_alt_middle_pan_active(scene is None or scene.maya_nav_enabled)


def _update_middle_axis(self, context):
    for _keymap, item in _axis_keymaps:
        item.active = self.ctrl_alt_middle_axis
    if _axis_keymaps:
        context.window_manager.keyconfigs.update()


def _set_alt_right_mouse_active(navigation_enabled):
    addon = bpy.context.preferences.addons.get(__package__)
    maya_enabled = addon is None or addon.preferences.maya_alt_right_mouse
    zbrush_enabled = addon is not None and addon.preferences.zbrush_alt_right_mouse
    for _keymap, item in _alt_right_mouse_keymaps:
        if item.ctrl:
            item.active = navigation_enabled and zbrush_enabled and addon.preferences.zbrush_ctrl_axis_switch
            continue
        is_3d = item.idname == MAYANAV_OT_zoom_or_pan.bl_idname
        item.active = navigation_enabled and (maya_enabled or (is_3d and zbrush_enabled))


def _update_alt_right_mouse(context):
    scene = getattr(context, 'scene', None)
    _set_alt_right_mouse_active(scene is None or scene.maya_nav_enabled)


def _update_maya_alt_right_mouse(self, context):
    if self.maya_alt_right_mouse and self.zbrush_alt_right_mouse:
        self.zbrush_alt_right_mouse = False
        return
    _update_alt_right_mouse(context)


def _update_zbrush_alt_right_mouse(self, context):
    if self.zbrush_alt_right_mouse and self.maya_alt_right_mouse:
        self.maya_alt_right_mouse = False
        return
    _update_alt_right_mouse(context)


class MAYANAV_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    navigation_type: bpy.props.EnumProperty(
        name="导航类型",
        items=_navigation_type_items,
        get=_get_navigation_type,
        set=_set_navigation_type,
    )

    # Keep the saved preference name when upgrading from the sculpt-only version.
    sculpt_right_mouse_orbit: bpy.props.BoolProperty(
        name="右键拖动旋转视图",
        description="在 3D 视图中，右键拖动可旋转视图，未拖动时松开右键或按住约 0.25 秒可执行当前模式的右键点击操作",
        default=False,
    )

    maya_alt_right_mouse: bpy.props.BoolProperty(
        name="Alt＋右键（Maya 风格）",
        description="在 3D 和 2D 编辑器中，Alt＋右键拖动缩放。在 3D 视图中保持右键并松开 Alt 后切换为平移",
        default=True,
        update=_update_maya_alt_right_mouse,
    )

    zbrush_alt_right_mouse: bpy.props.BoolProperty(
        name="Alt＋右键（ZBrush 风格）",
        description="在 3D 视图中，Alt＋右键拖动平移，保持右键并松开 Alt 后切换为缩放",
        default=False,
        update=_update_zbrush_alt_right_mouse,
    )

    zbrush_ctrl_axis_switch: bpy.props.BoolProperty(
        name="ALT+CTRL+右键切换正交视图",
        description="ZBrush 风格下先按住 Alt＋Ctrl，再用右键拖动，每次按下右键只切换一次相对视图，松开 Ctrl 转为平移",
        default=False,
        update=lambda self, context: _update_alt_right_mouse(context),
    )

    ctrl_alt_middle_axis: bpy.props.BoolProperty(
        name="ALT+CTRL+中键切换正交视图",
        description="在 3D 视图中按住 Alt 和 Ctrl，向上、下、左、右拖动中键切换相对正交视图",
        default=True,
        update=_update_middle_axis,
    )

    alt_middle_mouse_pan: bpy.props.BoolProperty(
        name="Alt＋中键平移视图",
        description="开启 Viewport Nav 时，在 3D 和 2D 编辑器中用 Alt＋中键拖动平移，关闭后使用当前键位配置的操作",
        default=True,
        update=_update_alt_middle_pan,
    )

    alt_left_mouse_orbit: bpy.props.BoolProperty(
        name="Alt＋左键拖动旋转视图",
        description="开启 Viewport Nav 时，在 3D 视图中用 Alt＋左键拖动旋转视图",
        default=True,
        update=_update_alt_left_orbit,
    )

    def draw(self, context):
        self.layout.prop(self, "navigation_type")
        for title, fields in (
            ("旋转视图", (
                ("alt_left_mouse_orbit", "ALT+左键拖动旋转"),
                ("sculpt_right_mouse_orbit", "右键拖动旋转"),
            )),
            ("平移与缩放", (
                ("maya_alt_right_mouse", "ALT+右键缩放，松开 ALT 平移（Maya）"),
                ("zbrush_alt_right_mouse", "ALT+右键平移，松开 ALT 缩放（ZBrush）"),
                ("alt_middle_mouse_pan", "ALT+中键平移"),
            )),
            ("正交视图", (
                ("ctrl_alt_middle_axis", "ALT+CTRL+中键切换正交视图"),
                ("zbrush_ctrl_axis_switch", "ALT+CTRL+右键切换正交视图"),
            )),
        ):
            column = self.layout.box().column(align=True)
            column.label(text=title)
            for prop, label in fields:
                column.prop(self, prop, text=label)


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

        if event.type == 'RIGHTMOUSE' and event.value == 'RELEASE':
            self.cancel(context)
            if self._dragged(event):
                return {'FINISHED'}
            return self._invoke_right_click(context)

        if event.type in {'MOUSEMOVE', 'INBETWEEN_MOUSEMOVE'}:
            if not self._dragged(event):
                return {'RUNNING_MODAL'}
            self.cancel(context)
            # Blender's native orbit ends on release of the button that invoked it.
            bpy.ops.view3d.rotate('INVOKE_DEFAULT')
            return {'FINISHED'}

        if event.type == 'TIMER' and monotonic() >= self._right_click_at:
            self.cancel(context)
            return self._invoke_right_click(context)

        if event.value in {'PRESS', 'RELEASE'}:
            self.cancel(context)
            return {'CANCELLED', 'PASS_THROUGH'}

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
                    or item.idname in {
                        cls.bl_idname, 'brush.stencil_control', 'paint.grab_clone', 'paintcurve.slide'
                    }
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
                    if result & {'FINISHED', 'RUNNING_MODAL', 'INTERFACE'}:
                        return {'FINISHED'}

        return {'FINISHED', 'PASS_THROUGH'}


class MAYANAV_OT_zoom_or_pan(bpy.types.Operator):
    bl_idname = "maya_nav.zoom_or_pan"
    bl_label = "Zoom or Pan 3D View"
    bl_options = {'INTERNAL'}

    # A fresh wrapper is needed when resuming native navigation: its modal
    # handler must be added after the new native handler, just as at RMB press.
    resume_mode: bpy.props.EnumProperty(
        items=(('START', "Start", ""), ('PAN', "Pan", ""), ('ZOOM', "Zoom", "")),
        default='START',
        options={'HIDDEN', 'SKIP_SAVE'},
    )

    @classmethod
    def poll(cls, context):
        return (
            context.scene is not None
            and context.scene.maya_nav_enabled
            and bpy.ops.view3d.zoom.poll()
        )

    def invoke(self, context, event):
        addon = context.preferences.addons.get(__package__)
        self._zbrush_style = addon is not None and addon.preferences.zbrush_alt_right_mouse
        self._axis_origin = None
        if self.resume_mode == 'START' and event.alt and event.ctrl:
            if (not self._zbrush_style or not addon.preferences.zbrush_ctrl_axis_switch
                    or context.area.type != 'VIEW_3D' or context.region.type != 'WINDOW'):
                return {'PASS_THROUGH'}
            self._axis_origin = (event.mouse_x, event.mouse_y)
            self._axis_switched = False
            context.window_manager.modal_handler_add(self)
            return {'RUNNING_MODAL'}
        self._mode = (
            self.resume_mode if self.resume_mode != 'START'
            else ('PAN' if self._zbrush_style else 'ZOOM')
        )
        self._switched = self.resume_mode == 'ZOOM' and self._zbrush_style
        self._needs_rmb_confirm = self.resume_mode != 'START'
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

        if event.type == 'RIGHTMOUSE' and event.value == 'RELEASE':
            if self._needs_rmb_confirm:
                # Resumed/switched native operators were not invoked by RMB press.
                self._pass_native_action(context, self._native_keymap_name(), 'CONFIRM', event)
            return {'FINISHED', 'PASS_THROUGH'}

        if event.type == 'WINDOW_DEACTIVATE' or (event.type == 'ESC' and event.value == 'PRESS'):
            return {'FINISHED', 'PASS_THROUGH'}

        if (
            not self._switched
            and event.type in {'LEFT_ALT', 'RIGHT_ALT'}
            and event.value == 'RELEASE'
            and not event.alt
        ):
            if self._zbrush_style:
                self._pass_native_action(context, 'View3D Move Modal', 'SWITCH_TO_ZOOM', event)
                self._mode = 'ZOOM'
            else:
                self._pass_native_action(context, 'View3D Zoom Modal', 'SWITCH_TO_MOVE', event)
                self._mode = 'PAN'
            self._switched = True
            self._needs_rmb_confirm = True

        # PASS_THROUGH alone lets the next modal handler receive the event.
        return {'PASS_THROUGH'}

    def _native_keymap_name(self):
        return 'View3D Move Modal' if self._mode == 'PAN' else 'View3D Zoom Modal'

    def _modal_axis_switch(self, context, event):
        if event.type == 'RIGHTMOUSE' and event.value == 'RELEASE':
            return {'FINISHED'}
        if event.type == 'WINDOW_DEACTIVATE' or (event.type == 'ESC' and event.value == 'PRESS'):
            return {'CANCELLED', 'PASS_THROUGH'}

        if not self.poll(context):
            return {'FINISHED', 'PASS_THROUGH'}

        # Releasing Ctrl returns to pan without requiring another RMB press.
        # Releasing Alt still switches to zoom, preserving the ZBrush gesture.
        if event.type.startswith('TIMER'):
            return {'PASS_THROUGH'}

        is_drag = event.type in {'MOUSEMOVE', 'INBETWEEN_MOUSEMOVE'}
        is_modifier_release = (
            event.type in {'LEFT_ALT', 'RIGHT_ALT', 'LEFT_CTRL', 'RIGHT_CTRL'}
            and event.value == 'RELEASE'
        )
        if (is_modifier_release or is_drag) and (not event.alt or not event.ctrl):
            mode = 'PAN' if event.alt else 'ZOOM'
            bpy.ops.maya_nav.zoom_or_pan('INVOKE_DEFAULT', resume_mode=mode)
            return {'FINISHED'}

        # Only a new RMB press arms another switch, even after smooth view ends.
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

    @staticmethod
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
    # Remove only the bindings owned by this add-on, not the native keymap.
    for bindings in (
        _right_mouse_orbit_keymaps, _alt_left_keymaps, _alt_middle_pan_keymaps,
        _alt_right_mouse_keymaps, _axis_keymaps,
    ):
        for keymap, item in bindings:
            keymap.keymap_items.remove(item)
        bindings.clear()


def set_enabled(enabled):
    keyconfigs = bpy.context.window_manager.keyconfigs
    # Removing entries also removes them from Blender's merged user keymap.
    # Never leave native-operator shortcuts installed while the switch is off.
    _remove_keymaps()
    if enabled and keyconfigs.addon:
        _register_keymaps(keyconfigs.addon)
        _set_alt_left_active(True)
        _set_alt_middle_pan_active(True)
        _set_alt_right_mouse_active(True)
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
        index = _get_navigation_type(addon.preferences)
        row.operator(
            MAYANAV_OT_switch_navigation_type.bl_idname,
            text=_NAVIGATION_TYPES_WITH_CUSTOM[index][1],
            icon='ARROW_LEFTRIGHT',
        )


_CLASSES = (
    MAYANAV_Preferences,
    MAYANAV_OT_switch_navigation_type,
    MAYANAV_OT_right_mouse_orbit,
    MAYANAV_OT_zoom_or_pan,
)


def _register_keymaps(kc):
    # Mode maps handle their own right click before the general viewport map.
    keymap_names = dict.fromkeys((
        _PAINT_FACE_KEYMAP, _PAINT_VERTEX_KEYMAP, 'Paint Curve',
        *_VIEW3D_MODE_KEYMAPS.values(), *_VIEW3D_COMMON_KEYMAPS,
    ))
    for name in keymap_names:
        space_type = 'VIEW_3D' if name in {'3D View', '3D View Generic'} else 'EMPTY'
        keymap = kc.keymaps.new(name=name, space_type=space_type, region_type='WINDOW')
        item = keymap.keymap_items.new(
            MAYANAV_OT_right_mouse_orbit.bl_idname, 'RIGHTMOUSE', 'PRESS', head=True
        )
        _right_mouse_orbit_keymaps.append((keymap, item))

    for name, space_type, operator in _GENERAL_ALT_LEFT + _ANIMATION_ALT_LEFT:
        keymap = kc.keymaps.new(name=name, space_type=space_type, region_type='WINDOW')
        item = keymap.keymap_items.new(operator, 'LEFTMOUSE', 'CLICK_DRAG', alt=True)
        _alt_left_keymaps.append((keymap, item))

    # 3D 和 2D 编辑器中的 Alt+中键平移与 Alt+右键操作。
    for name, space_type, pan, zoom in (
        ('3D View', 'VIEW_3D', 'view3d.move', MAYANAV_OT_zoom_or_pan.bl_idname),
        ('View2D', 'EMPTY', 'view2d.pan', 'view2d.zoom'),
        ('Image', 'IMAGE_EDITOR', 'image.view_pan', 'image.view_zoom'),
    ):
        keymap = kc.keymaps.new(name=name, space_type=space_type, region_type='WINDOW')
        middle = keymap.keymap_items.new(pan, 'MIDDLEMOUSE', 'CLICK_DRAG', alt=True)
        _alt_middle_pan_keymaps.append((keymap, middle))
        right = keymap.keymap_items.new(zoom, 'RIGHTMOUSE', 'PRESS', alt=True)
        _alt_right_mouse_keymaps.append((keymap, right))

    view = kc.keymaps['3D View']
    # Brush modes can consume Ctrl+Alt+RMB before the general viewport map.
    for name in ('3D View', 'Sculpt', 'Vertex Paint', 'Image Paint', 'Grease Pencil Draw Mode'):
        km = kc.keymaps[name]
        direct = km.keymap_items.new(
            MAYANAV_OT_zoom_or_pan.bl_idname, 'RIGHTMOUSE', 'PRESS', alt=True, ctrl=True, head=True
        )
        _alt_right_mouse_keymaps.append((km, direct))
    addon = bpy.context.preferences.addons.get(__package__)
    middle_axis_enabled = addon is None or addon.preferences.ctrl_alt_middle_axis
    for direction, axis in (
        ('NORTH', 'TOP'), ('SOUTH', 'BOTTOM'), ('EAST', 'RIGHT'), ('WEST', 'LEFT'),
    ):
        item = view.keymap_items.new("view3d.view_axis", 'MIDDLEMOUSE', 'CLICK_DRAG', alt=True, ctrl=True)
        _axis_keymaps.append((view, item))
        item.active = middle_axis_enabled
        item.direction = direction
        item.properties.type = axis
        item.properties.relative = True


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)

    # Older preferences selected ZBrush by enabling its checkbox alone.
    addon = bpy.context.preferences.addons.get(__package__)
    if addon is not None:
        prefs = addon.preferences
        if prefs.zbrush_alt_right_mouse and not prefs.is_property_set("maya_alt_right_mouse"):
            prefs.maya_alt_right_mouse = False
        # Upgrade existing ZBrush preferences without changing explicit choices.
        if not prefs.is_property_set("zbrush_ctrl_axis_switch"):
            prefs.zbrush_ctrl_axis_switch = prefs.zbrush_alt_right_mouse
        if not prefs.is_property_set("ctrl_alt_middle_axis"):
            prefs.ctrl_alt_middle_axis = not prefs.zbrush_alt_right_mouse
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
