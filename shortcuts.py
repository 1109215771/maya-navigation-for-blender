"""动画和物体原点快捷键。"""

import bpy


_keymaps = []
_global_keymaps = []


class MAYANAV_OT_jump_keyframe(bpy.types.Operator):
    bl_idname = "maya_nav.jump_keyframe"
    bl_label = "Jump to Keyframe"

    next: bpy.props.BoolProperty(default=True)

    @classmethod
    def poll(cls, context):
        return (
            context.area is not None
            and context.scene is not None
            and context.scene.maya_nav_enabled
            and bpy.ops.screen.keyframe_jump.poll()
        )

    def execute(self, context):
        area = context.area
        if area.type == 'GRAPH_EDITOR' or (
            area.type == 'DOPESHEET_EDITOR' and area.ui_type != 'TIMELINE'
        ):
            return bpy.ops.screen.keyframe_jump(next=self.next)

        scene = context.scene
        selected_only = scene.show_keys_from_selected_only
        try:
            if not selected_only:
                scene.show_keys_from_selected_only = True

            # 在 3D 视图中沿用当前工作区时间线的可见关键帧。
            if area.type == 'VIEW_3D':
                for timeline in context.screen.areas:
                    if timeline.ui_type == 'TIMELINE':
                        region = next(region for region in timeline.regions if region.type == 'WINDOW')
                        with context.temp_override(area=timeline, region=region):
                            return bpy.ops.screen.keyframe_jump(next=self.next)

                # 工作区没有时间线时，Blender 原生跳转使用活动物体。
                obj = context.active_object
                if not obj or not obj.select_get() or not obj.visible_get():
                    return {'CANCELLED'}

            return bpy.ops.screen.keyframe_jump(next=self.next)
        finally:
            if not selected_only:
                scene.show_keys_from_selected_only = selected_only


def _bind(keymap, operator, key, **modifiers):
    item = keymap.keymap_items.new(operator, key, 'PRESS', **modifiers)
    _keymaps.append((keymap, item))
    return item


def set_enabled(enabled):
    # Remove switch-controlled bindings rather than leaving inactive entries.
    _remove_bindings(_keymaps)
    keyconfigs = bpy.context.window_manager.keyconfigs
    if enabled and keyconfigs.addon:
        _register_toggle_keymaps(keyconfigs.addon)
    keyconfigs.update()


def _remove_bindings(bindings):
    for keymap, item in bindings:
        keymap.keymap_items.remove(item)
    bindings.clear()


def _register_toggle_keymaps(config):
    for name, space_type in (
        ("3D View", "VIEW_3D"),
        ("Dopesheet", "DOPESHEET_EDITOR"),
        ("Graph Editor", "GRAPH_EDITOR"),
    ):
        keymap = config.keymaps.new(name=name, space_type=space_type, region_type='WINDOW')
        for event, forward in (('WHEELUPMOUSE', False), ('WHEELDOWNMOUSE', True)):
            item = _bind(keymap, MAYANAV_OT_jump_keyframe.bl_idname, event, alt=True, ctrl=True)
            item.properties.next = forward

    animation = config.keymaps.new(name='Animation', space_type='EMPTY')
    frame_start = _bind(animation, "screen.frame_jump", 'SPACE', shift=True)
    frame_start.properties.end = False

    insert_menu = _bind(animation, "wm.call_menu_pie", 'S', alt=True)
    insert_menu.properties.name = "ANIM_MT_keyframe_insert_pie"

    window = config.keymaps.new(name='Window', space_type='EMPTY')
    origin = _bind(window, "wm.context_toggle", 'D')
    origin.properties.data_path = "scene.tool_settings.use_transform_data_origin"


def register():
    bpy.utils.register_class(MAYANAV_OT_jump_keyframe)
    config = bpy.context.window_manager.keyconfigs.addon
    if not config:
        return
    # Preserve the deliberately independent global Alt+Shift+S animation menu.
    window = config.keymaps.new(name='Window', space_type='EMPTY')
    global_menu = window.keymap_items.new("wm.call_menu_pie", 'S', 'PRESS', alt=True, shift=True)
    _global_keymaps.append((window, global_menu))
    global_menu.properties.name = "ANIM_MT_keyframe_insert_pie"


def unregister():
    set_enabled(False)
    _remove_bindings(_global_keymaps)
    bpy.context.window_manager.keyconfigs.update()
    if MAYANAV_OT_jump_keyframe.is_registered:
        bpy.utils.unregister_class(MAYANAV_OT_jump_keyframe)
