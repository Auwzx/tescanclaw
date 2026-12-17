---
name: tescanclaw
description: 使用 KlayoutClaw 在 KLayout 中设计、修改或检查 Tescan EBL 电极、minipad、Marker、Origin、曝光范围和配套图层。适用于从样品尺寸布线或修复指定版图，不用于普通看图。
metadata:
  short-description: Build and validate Tescan EBL electrode layouts
---

# TescanClaw

长度用 μm，间距量成品边缘间的欧氏距离。遵守本次明确指定的参数和修改范围。分步任务只做当前一步。

## 开始前

- 新设计只用本次输入、随附模板和规则。不要读取旧项目、显微图或当前画布来推算几何。仅在明确指定参考或续改时查看指定范围，先量焊盘尺寸、中心、图层和净距。保留指定部分，其余坐标重算。遇到约束冲突说明实测值。
- 需要规划电极或曝光时，缺样品尺寸先询问并等待。尺寸按 X × Y，中心默认 (0,0)，指定偏移只移动样品，整个电极外包络仍以原点为中心。若 |x| 或 |y| **超过** 48，先提示「样品位置靠近边缘，请确认」，得到确认再画。恰好 48 可继续。样品与规划框默认不画。
- 通过 klayoutclaw 的 `ping` 确认连接。新设计用 `create_layout` 新建独立面板，多个项目逐个用 Open in New Panel。修改前用 `get_layout_info` 核对目标，禁止清空无关视图。通过 `execute_script` 运行 pya。

## 绘制顺序

1. 新图先选 Tescan EBL 工艺并加载 [图层模板](assets/tescan.lyp)。同一步在 0/2 放三个 10 × 10 Marker Box，中心为 (50,50)、(50,−50)、(−50,−50)，用 [工艺函数](scripts/technology.py) 在 0/3、1/3 各放一个中心 (50,50)、尺寸 0.1 的 Tescan Origin。核验并固定后才规划电极。自定义坐标按中心解释，省略 Marker 或 Origin 只影响被点名的一项。
2. 布线前读 [几何与净距](references/routing.md)。先排 minipad，再联合规划接触方向、大焊盘和走线。默认在 4–8 路中取满足间距的最大值。红 0/1 包含接触条到 minipad 的整条小电极，蓝 1/1 包含 minipad、大引线和大焊盘。两层距 Marker 均 ≥5。
3. 初画用 Path 中心线与宽度。走线只用钝角，弯后连续渐宽，小线 1→5，大线 10→20，焊盘入口正交。按 [工艺与回读](references/validation.md) 一次性转填充多边形并分别 merge 两个 Graphic 层。默认为两层各生成一个 Tescan Exposure，0/3 同时包住全部 Marker。禁止用手画框替代 PCell。
4. 完成或修订时在当前项目内交付同名 GDS、OAS、LYP。按上述回读清单核对两种版图和显示，使用 `screenshot` 放大检查。报告通道选择、宽度、重叠深度与面积、最小净距、曝光、原点、可见性、文件路径和未通过或未实测项。
