# Viewport Navigation / Blender 视图导航

Maya and ZBrush-style navigation presets for Blender's 3D and 2D editors. / 在 Blender 的三维视图及二维编辑器中提供 Maya 与 ZBrush 导航预设。

## Install / 安装

Download [maya_navigation-1.6.6.zip](dist/maya_navigation-1.6.6.zip) and use Preferences → Get Extensions → Install from Disk. The manifest specifies Blender 4.2+. Development validation: Blender 5.3.0 registration/unregistration and Python syntax; not all gestures or older versions are verified.

下载上方 ZIP，在 Blender 偏好设置中选择从磁盘安装。插件顶栏可开关导航，并可切换 Maya / ZBrush 预设。偏好设置内可逐项配置。

## v1.6.6

- Updated 2D navigation bindings, including the UV editor and image-paint context.
- F-Curve Graph Editor zoom now handles horizontal and vertical mouse movement independently.
- Other 2D editors retain the configured zoom axis.

GPL-3.0-or-later (as declared in the extension manifest).