# 工艺与回读

## PCell 和图层

通过 `execute_script` 在同一段 pya 代码中加载 [辅助函数](../scripts/technology.py) 并调用所需函数，可用 `exec(open(helper_path, encoding="utf-8").read())`。新建视图用 `_layout_view.active_cellview().technology = "Tescan EBL"`。先调用 `place_origins(_layout, _top_cell)`，合并后调用 `place_exposures(_layout, _top_cell)`。无 Tescan 库时先恢复插件。修改已有图时只更新对应实例，勿叠加。

- 对每个 Graphic 的世界坐标包围盒取最小外接正方形并向外留 5。0/1 先并入所有指定 Marker。中心取合并包围盒中心，边长为长边加 10，按 DBU 向外取整。将 Exposure 左下角对准正方形左下。0/3 和 1/3 的 Exposed layers 分别为字符串 `"0"`、`"1"`。保留 Origin、Exposure 层级和生成图形的 `tescanformat.LAYERS` 属性。仅明确要求纯电极时省略曝光。
- 使用模板中的 Marker、Technologic、Graphic 三组，不新增旧 0/0、1/0。技术层默认分别红蓝空心边框，清除填色，dither 1，层级 0..1000。加载 LYP 可能自动补色，默认样式在加载后和保存前调用 `hollow_exposures(_layout_view)`。修改时复制 LayerProperties 并用 `view.set_layer_properties` 写回。LYP 已有层级范围时不要再调用 `add_missing_layers()`。
- 保留用户调整的名称、颜色和填充，备份旧 LYP 后从视图另存。空 Marker 层用 `0/2@1` 保留，明确只留空组时用 `<group-members/>`。每次重开版图加载同名 LYP。单独 Ctrl+S 不能替代保存层配置。

## 验收

1. 分别在两层目标几何上用 `pya.Region` 将 Path、Box、Polygon 转填充并 merge 一次。保存前保留按网络拆分的预期区域、接触段和焊盘，以便合并后仍能量宽和重叠。保留无关对象、层级和属性，尤其别合并技术层的零宽 Origin。
2. 分别从磁盘回读 GDS、OAS，以各自 DBU 换算。递归遍历并应用实例变换，与预期区域做 XOR。逐路确认样品接触 → 唯一 minipad → 唯一大焊盘。查跨网短接、断开、悬空碎片、孔洞、接缝、T 形尖端。用交集面积乘 DBU² 量交叠，并量小线沿中心线入盘深度。
3. 按 [间距表](routing.md) 分对检查。先排除交叠和相切，再用 `Region.separation_check` 的 Euclidian 度量，阈值换算为 DBU。薄样品例外仅拆出对应两段，仍检查与其余段的组合。于两端、弯前后及多个中间位置沿法向实测线宽，核对起渐点、单调性和最大宽度，排除末端突宽和斜接尖角。
4. 核对每个 Marker 中心、尺寸和双层避让。核验各技术层恰有一个对应曝光与一个原点（按用户覆盖调整），实测世界坐标范围、外扩、覆盖、层号、属性值和原点位置及尺寸，检查冗余对象。交换格式可能只保留求值后的子单元。区分可编辑 PCell 身份和实际图形，分别报告。
5. 重新加载 LYP 检查组、成员源、可见性、颜色与重复条目。执行 `view.show_all_cells()`，必要时关掉 `view_menu.show_cell_boxes`，逐一开关两个技术层并测试改色后恢复。放大检查每个折角、接入点及角位大焊盘的外轮廓。发现问题先修复再复测。
