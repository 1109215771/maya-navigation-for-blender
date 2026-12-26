bl_info = {
    "name": "Viewport Navigation",
    "author": "Liya",
    "version": (1, 4, 8),
    "blender": (4, 2, 0),
    "location": "Topbar",
    "description": "提供 Maya 和 ZBrush 视图导航预设及常用快捷键",
    "category": "Interface",
}

import bpy

from . import navigation, shortcuts


def _update_enabled(scene, context):
    navigation.update_enabled(scene, context)
    shortcuts.set_enabled(scene.maya_nav_enabled)


def register():
    if hasattr(bpy.types.Scene, "maya_nav_enabled"):
        return

    bpy.types.Scene.maya_nav_enabled = bpy.props.BoolProperty(
        name="Viewport Navigation",
        description="切换视图导航快捷键。可在插件偏好设置中选择 Maya 或 ZBrush 预设",
        default=True,
        update=_update_enabled,
    )
    try:
        navigation.register()
        shortcuts.register()
        windows = bpy.context.window_manager.windows
        enabled = not windows or windows[0].scene.maya_nav_enabled
        navigation.set_enabled(enabled)
        shortcuts.set_enabled(enabled)
    except Exception:
        unregister()
        raise


def unregister():
    shortcuts.unregister()
    navigation.unregister()
    if hasattr(bpy.types.Scene, "maya_nav_enabled"):
        del bpy.types.Scene.maya_nav_enabled
