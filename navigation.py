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
_alt_left_keymaps = []
_keyframe_wheel_keymaps = []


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



# --- 核心逻辑：动态开关快捷键 ---

def toggle_maya_nav_keymaps(is_enabled):
    for _keymap, item in _alt_left_keymaps:
        item.active = is_enabled

    wm = bpy.context.window_manager
    # 获取插件相关的按键配置
    kc = wm.keyconfigs.addon
    if not kc:
        return

    # 3D View 键位映射（用于 3D 操作）
    km_3dview = kc.keymaps.get('3D View')
    if km_3dview:
        for kmi in km_3dview.keymap_items:
            # 找到我们注册的 Alt + 右键 缩放操作 (3D)
            if kmi.type == 'RIGHTMOUSE' and kmi.alt and kmi.idname == "view3d.zoom":
                kmi.active = is_enabled
            # 找到我们注册的 Alt + 中键 平移操作 (3D)
            if kmi.type == 'MIDDLEMOUSE' and kmi.alt and not kmi.ctrl and kmi.idname == "view3d.move":
                kmi.active = is_enabled
            # 找到我们注册的 Alt + Ctrl + 中键 切换正交视图操作 (四个方向)
            if kmi.type == 'MIDDLEMOUSE' and kmi.alt and kmi.ctrl and kmi.idname == "view3d.view_axis":
                kmi.active = is_enabled
    
    # View2D 键位映射（用于 2D 平移和缩放）
    km_view2d = kc.keymaps.get('View2D')
    if km_view2d:
        for kmi in km_view2d.keymap_items:
            # 找到我们注册的 Alt + 右键 缩放操作 (2D)
            if kmi.type == 'RIGHTMOUSE' and kmi.alt and kmi.idname == "view2d.zoom":
                kmi.active = is_enabled
            # 找到我们注册的 Alt + 中键 平移操作 (2D)
            if kmi.type == 'MIDDLEMOUSE' and kmi.alt and not kmi.ctrl and kmi.idname == "view2d.pan":
                kmi.active = is_enabled
    
    # Image 键位映射（用于图像平移和缩放）
    km_image = kc.keymaps.get('Image')
    if km_image:
        for kmi in km_image.keymap_items:
            # 找到我们注册的 Alt + 右键 缩放操作 (Image)
            if kmi.type == 'RIGHTMOUSE' and kmi.alt and kmi.idname == "image.view_zoom":
                kmi.active = is_enabled
            # 找到我们注册的 Alt + 中键 平移操作 (Image)
            if kmi.type == 'MIDDLEMOUSE' and kmi.alt and not kmi.ctrl and kmi.idname == "image.view_pan":
                kmi.active = is_enabled
    
    # Animation 键位映射（用于动画操作）
    km_anim_channels = kc.keymaps.get('Animation')
    if km_anim_channels:
        for kmi in km_anim_channels.keymap_items:
            # 找到我们注册的 SHIFT+空格键时间线跳转操作
            if (
                kmi.type == 'SPACE'
                and kmi.shift
                and not kmi.ctrl
                and kmi.idname == "screen.frame_jump"
            ):
                kmi.active = is_enabled
            # 找到我们注册的 ALT+S 饼菜单调用操作
            if kmi.type == 'S' and kmi.alt and kmi.idname == "wm.call_menu_pie":
                kmi.active = is_enabled
    
    # Window 键位映射（用于窗口操作）
    km_window = kc.keymaps.get('Window')
    if km_window:
        for kmi in km_window.keymap_items:
            # 找到我们注册的 D 键变换原点操作
            if kmi.type == 'D' and kmi.idname == "wm.context_toggle" and kmi.properties.data_path == "scene.tool_settings.use_transform_data_origin":
                kmi.active = is_enabled

def update_maya_nav(self, context):
    """当顶部按钮被点击时触发"""
    is_enabled = context.scene.maya_nav_enabled
    
    # 2. 切换缩放轴向 (开启时设为水平滑动)
    if is_enabled:
        context.preferences.inputs.view_zoom_axis = 'HORIZONTAL'
    
    # 3. 动态激活/禁用快捷键
    toggle_maya_nav_keymaps(is_enabled)

# --- UI 绘制 ---

def draw_nav_button(self, context):
    if context.region and context.region.alignment == 'RIGHT':
        return

    layout = self.layout
    scene = context.scene
    
    # 只在工作区列表一侧显示，避免在 View Layer 一侧重复显示。
    row = layout.row(align=True)
    row.prop(scene, "maya_nav_enabled", text="Maya Nav", toggle=True)

# --- 注册与注销 ---

def register():
    if hasattr(bpy.types.Scene, "maya_nav_enabled"):
        # Blender 重载插件时属性可能已经存在，但 UI 回调仍需确保挂载。
        try:
            bpy.types.TOPBAR_HT_upper_bar.remove(draw_nav_button)
        except (ValueError, RuntimeError):
            pass
        bpy.types.TOPBAR_HT_upper_bar.append(draw_nav_button)
        return

    bpy.utils.register_class(MAYANAV_OT_jump_keyframe)

    # 1. 注册场景变量
    bpy.types.Scene.maya_nav_enabled = bpy.props.BoolProperty(
        name="Maya Navigation",
        description="开启后可在常规和动画编辑器使用 Alt+左键拖动导航，也可使用 Alt+右键缩放、Alt+中键平移和 Alt+Ctrl+中键切换正交视图",
        default=True,
        update=update_maya_nav
    )
    
    # 2. 注册快捷键 (初始状态为关闭)
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon
    if kc:
        for name, space_type, operator in _GENERAL_ALT_LEFT + _ANIMATION_ALT_LEFT:
            keymap = kc.keymaps.new(name=name, space_type=space_type, region_type='WINDOW')
            item = keymap.keymap_items.new(operator, 'LEFTMOUSE', 'CLICK_DRAG', alt=True)
            _alt_left_keymaps.append((keymap, item))

        for name, space_type in (
            ("3D View", "VIEW_3D"),
            ("Dopesheet", "DOPESHEET_EDITOR"),
            ("Graph Editor", "GRAPH_EDITOR"),
        ):
            keymap = kc.keymaps.new(name=name, space_type=space_type, region_type='WINDOW')
            for event, forward in (('WHEELUPMOUSE', False), ('WHEELDOWNMOUSE', True)):
                item = keymap.keymap_items.new(
                    MAYANAV_OT_jump_keyframe.bl_idname, event, 'PRESS', alt=True, ctrl=True
                )
                item.properties.next = forward
                _keyframe_wheel_keymaps.append((keymap, item))

        # 获取或创建 3D View 键位映射（用于 3D 操作）
        km_3dview = kc.keymaps.get('3D View')
        if not km_3dview:
            km_3dview = kc.keymaps.new(name='3D View', space_type='VIEW_3D')
        # 为 view3d.move 注册 ANY 事件 (Alt+中键)
        kmi_pan_3d = km_3dview.keymap_items.new("view3d.move", 'MIDDLEMOUSE', 'CLICK_DRAG', alt=True)
        kmi_pan_3d.active = True
        # 为 view3d.zoom 注册 ANY 事件 (Alt+右键)
        kmi_zoom_3d = km_3dview.keymap_items.new("view3d.zoom", 'RIGHTMOUSE', 'PRESS', alt=True)
        kmi_zoom_3d.active = True

        # 上视图 (NORTH)
        kmi_view_top = km_3dview.keymap_items.new("view3d.view_axis", 'MIDDLEMOUSE', 'CLICK_DRAG', alt=True, ctrl=True)
        # 注意：direction 是 kmi 对象的成员，控制触发条件
        kmi_view_top.direction = 'NORTH' 
        # 注意：type 是操作符 view3d.view_axis 的内部参数
        kmi_view_top.properties.type = 'TOP'
        kmi_view_top.properties.relative = True  # 勾选“相对”选项
        kmi_view_top.active = True

        # 下视图 (SOUTH)
        kmi_view_bottom = km_3dview.keymap_items.new("view3d.view_axis", 'MIDDLEMOUSE', 'CLICK_DRAG', alt=True, ctrl=True)
        kmi_view_bottom.direction = 'SOUTH'
        kmi_view_bottom.properties.type = 'BOTTOM'
        kmi_view_bottom.properties.relative = True  # 勾选“相对”选项
        kmi_view_bottom.active = True

        # 右视图 (EAST)
        kmi_view_right = km_3dview.keymap_items.new("view3d.view_axis", 'MIDDLEMOUSE', 'CLICK_DRAG', alt=True, ctrl=True)
        kmi_view_right.direction = 'EAST'
        kmi_view_right.properties.type = 'RIGHT'
        kmi_view_right.properties.relative = True  # 勾选“相对”选项
        kmi_view_right.active = True

        # 左视图 (WEST)
        kmi_view_left = km_3dview.keymap_items.new("view3d.view_axis", 'MIDDLEMOUSE', 'CLICK_DRAG', alt=True, ctrl=True)
        kmi_view_left.direction = 'WEST'
        kmi_view_left.properties.type = 'LEFT'
        kmi_view_left.properties.relative = True  # 勾选“相对”选项
        kmi_view_left.active = True
        
        # 获取或创建 View2D 键位映射 (用于 2D 平移和缩放)
        km_view2d = kc.keymaps.get('View2D')
        if not km_view2d:
            km_view2d = kc.keymaps.new(name='View2D', space_type='EMPTY')
        # 为 view2d.pan 注册 ANY 事件 (Alt+中键)
        kmi_pan_2d = km_view2d.keymap_items.new("view2d.pan", 'MIDDLEMOUSE', 'CLICK_DRAG', alt=True)
        kmi_pan_2d.active = True
        # 为 view2d.zoom 注册 ANY 事件 (Alt+右键)
        kmi_zoom_2d = km_view2d.keymap_items.new("view2d.zoom", 'RIGHTMOUSE', 'PRESS', alt=True)
        kmi_zoom_2d.active = True
        
        # 获取或创建 Image 键位映射 (用于图像平移和缩放)
        km_image = kc.keymaps.get('Image')
        if not km_image:
            km_image = kc.keymaps.new(name='Image', space_type='IMAGE_EDITOR')
        # 为 image.view_pan 注册 ANY 事件 (Alt+中键)
        kmi_pan_image = km_image.keymap_items.new("image.view_pan", 'MIDDLEMOUSE', 'CLICK_DRAG', alt=True)
        kmi_pan_image.active = True
        # 为 image.view_zoom 注册 ANY 事件 (Alt+右键)
        kmi_zoom_image = km_image.keymap_items.new("image.view_zoom", 'RIGHTMOUSE', 'PRESS', alt=True)
        kmi_zoom_image.active = True
        
        # 添加 Animation 键位映射 (动画的类别)
        km_anim_channels = kc.keymaps.get('Animation')
        if not km_anim_channels:
            km_anim_channels = kc.keymaps.new(name='Animation', space_type='EMPTY')
        
        # 为 screen.frame_jump 注册 SHIFT+空格键 (跳转到时间线开始)
        kmi_frame_start = km_anim_channels.keymap_items.new("screen.frame_jump", 'SPACE', 'PRESS', shift=True)
        kmi_frame_start.properties.end = False  # 跳转到开始
        kmi_frame_start.active = True
        
        # 为 wm.call_menu_pie 注册 ALT+S (调用关键帧插入饼菜单)
        kmi_pie_menu = km_anim_channels.keymap_items.new("wm.call_menu_pie", 'S', 'PRESS', alt=True)
        kmi_pie_menu.properties.name = "ANIM_MT_keyframe_insert_pie"  # 饼菜单名称
        kmi_pie_menu.active = True
        
        # 添加 Window 键位映射 (窗口类别)
        km_window = kc.keymaps.get('Window')
        if not km_window:
            km_window = kc.keymaps.new(name='Window', space_type='EMPTY')
        
        # 为 scene.tool_settings.use_transform_data_origin 注册 D 键
        # 第一行：操作符类别 wm.context_toggle
        # 第二行：具体命令 scene.tool_settings.use_transform_data_origin
        kmi_transform_origin = km_window.keymap_items.new("wm.context_toggle", 'D', 'PRESS')
        kmi_transform_origin.properties.data_path = "scene.tool_settings.use_transform_data_origin"
        kmi_transform_origin.active = True

        # 为 wm.call_menu_pie 注册全局 ALT+SHIFT+S (调用关键帧插入饼菜单)
        kmi_pie_menu_global = km_window.keymap_items.new(
            "wm.call_menu_pie", 'S', 'PRESS', alt=True, shift=True
        )
        kmi_pie_menu_global.properties.name = "ANIM_MT_keyframe_insert_pie"
        kmi_pie_menu_global.active = True
    
    # 3. 添加到 Blender 顶部栏
    bpy.types.TOPBAR_HT_upper_bar.append(draw_nav_button)

def unregister():
    for keymap, item in _keyframe_wheel_keymaps:
        keymap.keymap_items.remove(item)
    _keyframe_wheel_keymaps.clear()
    bpy.utils.unregister_class(MAYANAV_OT_jump_keyframe)

    for keymap, item in _alt_left_keymaps:
        keymap.keymap_items.remove(item)
    _alt_left_keymaps.clear()

    # 清理 UI
    try:
        bpy.types.TOPBAR_HT_upper_bar.remove(draw_nav_button)
    except (ValueError, RuntimeError):
        pass
    
    # 清理快捷键 (从 3D View 和 View2D 键位映射中移除我们添加的键位)
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon
    if kc:
        # 清理 3D View 键位映射 (3D 平移、缩放和正交视图切换)
        km_3dview = kc.keymaps.get('3D View')
        if km_3dview:
            kmis_to_remove = []
            for kmi in km_3dview.keymap_items:
                if (kmi.type == 'RIGHTMOUSE' and kmi.alt and kmi.idname == "view3d.zoom") or \
                   (kmi.type == 'MIDDLEMOUSE' and kmi.alt and not kmi.ctrl and kmi.idname == "view3d.move") or \
                   (kmi.type == 'MIDDLEMOUSE' and kmi.alt and kmi.ctrl and kmi.idname == "view3d.view_axis"):
                    kmis_to_remove.append(kmi)
            for kmi in kmis_to_remove:
                km_3dview.keymap_items.remove(kmi)
        
        # 清理 View2D 键位映射 (2D 平移和缩放)
        km_view2d = kc.keymaps.get('View2D')
        if km_view2d:
            kmis_to_remove = []
            for kmi in km_view2d.keymap_items:
                if (kmi.type == 'RIGHTMOUSE' and kmi.alt and kmi.idname == "view2d.zoom") or \
                   (kmi.type == 'MIDDLEMOUSE' and kmi.alt and not kmi.ctrl and kmi.idname == "view2d.pan"):
                    kmis_to_remove.append(kmi)
            for kmi in kmis_to_remove:
                km_view2d.keymap_items.remove(kmi)
        
        # 清理 Image 键位映射 (图像平移和缩放)
        km_image = kc.keymaps.get('Image')
        if km_image:
            kmis_to_remove = []
            for kmi in km_image.keymap_items:
                if (kmi.type == 'RIGHTMOUSE' and kmi.alt and kmi.idname == "image.view_zoom") or \
                   (kmi.type == 'MIDDLEMOUSE' and kmi.alt and not kmi.ctrl and kmi.idname == "image.view_pan"):
                    kmis_to_remove.append(kmi)
            for kmi in kmis_to_remove:
                km_image.keymap_items.remove(kmi)
        
        # 清理 Animation Channels 键位映射 (动画操作)
        km_anim_channels = kc.keymaps.get('Animation')
        if km_anim_channels:
            kmis_to_remove = []
            for kmi in km_anim_channels.keymap_items:
                # 找到我们注册的 SHIFT+空格键时间线跳转操作
                if (
                    kmi.type == 'SPACE'
                    and kmi.shift
                    and not kmi.ctrl
                    and kmi.idname == "screen.frame_jump"
                ):
                    kmis_to_remove.append(kmi)

                # 找到我们注册的 ALT+S 饼菜单调用操作
                if kmi.type == 'S' and kmi.alt and kmi.idname == "wm.call_menu_pie":
                    kmis_to_remove.append(kmi)
            for kmi in kmis_to_remove:
                km_anim_channels.keymap_items.remove(kmi)
        
        # 清理 Window 键位映射 (窗口操作和全局关键帧菜单)
        km_window = kc.keymaps.get('Window')
        if km_window:
            kmis_to_remove = []
            for kmi in km_window.keymap_items:
                # 找到我们注册的 D 键变换原点操作
                if kmi.type == 'D' and kmi.idname == "wm.context_toggle" and kmi.properties.data_path == "scene.tool_settings.use_transform_data_origin":
                    kmis_to_remove.append(kmi)
                # 找到我们注册的 ALT+SHIFT+S 全局关键帧饼菜单
                if (
                    kmi.type == 'S'
                    and kmi.alt
                    and kmi.shift
                    and kmi.idname == "wm.call_menu_pie"
                    and kmi.properties.name == "ANIM_MT_keyframe_insert_pie"
                ):
                    kmis_to_remove.append(kmi)
            for kmi in kmis_to_remove:
                km_window.keymap_items.remove(kmi)
    
    # 删除变量
    if hasattr(bpy.types.Scene, "maya_nav_enabled"):
        del bpy.types.Scene.maya_nav_enabled
