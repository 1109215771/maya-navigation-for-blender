bl_info = {
    "name": "Viewport Navigation",
    "author": "Liya",
    "version": (1, 6, 6),
    "blender": (4, 2, 0),
    "location": "Topbar",
    "description": "提供 Maya 和 ZBrush 风格的 3D 与 2D 视图导航",
    "category": "Interface",
}

import bpy

from . import navigation


def register():
    if hasattr(bpy.types.Scene, "maya_nav_enabled"):
        return

    bpy.types.Scene.maya_nav_enabled = bpy.props.BoolProperty(
        name="Viewport Navigation",
        description="切换视图导航快捷键。可在插件偏好设置中选择 Maya 或 ZBrush 预设",
        default=True,
        update=navigation.update_enabled,
    )
    try:
        navigation.register()
        windows = bpy.context.window_manager.windows
        enabled = not windows or windows[0].scene.maya_nav_enabled
        navigation.set_enabled(enabled)
    except Exception:
        unregister()
        raise


def unregister():
    navigation.unregister()
    if hasattr(bpy.types.Scene, "maya_nav_enabled"):
        del bpy.types.Scene.maya_nav_enabled
