# cable-drawing

一个用于线束工程图生成、修订及PDF转CAD工作流的 Codex 技能，附带可运行的虚构制图演示。重点是逐芯连接可追溯、确认状态可靠、卡扣与孔号同步、逐根颜色文字、正式图框和编号保护，以及原生CAD保存重开验收。

本包只包含通用规则、原创通用接头示意、无业务信息的空白图框和从零构造的虚构案例。没有真实项目图纸、公司标识、接线数据或第三方厂家手册。

## 内容

| 路径 | 用途 |
| --- | --- |
| `SKILL.md` | 技能入口与工作顺序 |
| `references/drawing-rules.md` | 确认、总成、针位、线色与图框保护规则 |
| `references/input-schema.md` | 演示输入结构和支持边界 |
| `references/release-checklist.md` | 制图验收与公开分享检查 |
| `references/cad-conversion.md` | PDF转DXF、特殊线型与原生CAD往返验收规则 |
| `scripts/build_demo.py` | 四个固定虚构布局的生成入口 |
| `assets/connectors/` | 原创通用接头 JSON、SVG、DXF 示意 |
| `templates/blank_frame.pdf`、`templates/blank_frame.svg` | 无公司标识与业务值的空白图框 |
| `examples/fictional/synthetic.json` | 虚构演示输入 |
| `examples/fictional/` | 演示总册、单张 PDF 和 SVG |
| `requirements.txt` | 演示运行依赖 |

接头素材表达示意几何，不是实际厂商型号的生产 CAD，也不证明针序、额定参数或配合兼容性。演示中的尺寸、颜色和连接只对虚构案例成立。

## 安装技能

保留本仓库完整目录结构，将它放到 Codex 的技能目录中，例如 `~/.codex/skills/cable-drawing/`，使 `SKILL.md` 位于该目录第一层。若已有同名技能，先比较并保留原有内容；分享或查看本包不需要覆盖正在使用的技能。

安装后可明确调用 `$cable-drawing`，并提供自己的线表、接口依据、当前正式图框与本次修改范围。技能规则帮助组织工作；真实项目数据与确认依据仍须由该项目提供，不能从本包演示继承。

## 运行虚构演示

在仓库根目录操作。先检查项目已有解释器和环境，默认复用兼容环境，不为每次生成另建环境。下面的 `python3` 应替换为实际选定的 Python 解释器；仅在该环境缺少依赖时安装：

```sh
python3 -m pip install -r requirements.txt
python3 scripts/build_demo.py --output demo-output
```

`--output` 默认也是 `demo-output`。相对路径按仓库根目录解析，绝对路径也可用。输出目录包含 `assets/connectors/`、`templates/`、`examples/fictional/` 和 `manifest.json`，便于独立查看。生成时先完成演示总册，再从总册拆分单张 PDF；SVG 与 PDF 使用同一绘图场景。

演示文字为英文；PDF 默认使用 Helvetica，SVG 使用 `sans-serif`。需要更换 PDF 字体时可指定可用的 TTF 文件：

```sh
python3 scripts/build_demo.py --output demo-output --font /path/to/font.ttf
```

也可通过 `CABLE_DRAWING_FONT` 环境变量提供字体路径。路径应指向使用者有权使用的字体文件；本包不包含第三方字体。使用 `--output .` 会在仓库内重新生成同名演示资产，仅在确实需要刷新附带产物时使用。

需要隔离依赖时，为这个项目建立一次专用环境并复用，在项目说明中记录用途、解释器版本和退役条件。演示结果可以按输出目录区分，不复制整套环境。

## 四个演示

| 演示文件名 | 展示内容 |
| --- | --- |
| `small_double_row` | 小孔数双排、孔内直接斜接与逐根颜色文字 |
| `y_branch` | 共用接头与两个独立分支，不添加电气短接 |
| `ribbon_fanout` | 排线从壳边引出并扇形收束 |
| `circular_expanded` | 圆形接头逐针展开，配虚构针序小图 |

合订本为 `examples/fictional/demo_booklet.pdf`。每个同名单张同时提供 PDF 与 SVG；空白图框的业务字段保持为空。

## 能力边界

`build_demo.py` 读取附带的固定 `synthetic.json`，演示已实现的四种布局。它没有任意输入文件参数，不是任意线表导入器，也不自动确认电气连接、识别实际接头、验证实际针序或更新任意正式 PDF。修改或扩展数据前先阅读 [输入格式](references/input-schema.md)；新增布局需要同步实现渲染与验证。

实际项目应按 [制图规则](references/drawing-rules.md) 接入自己的源记录和确认历史。已有正式图纸要沿用其当前图框、标识、编号、名称、版本和文件名，不用本包空白模板覆盖；完成总册后按已核实映射拆分。图纸状态与演示是否运行成功是两回事。

### PDF转CAD

[CAD转换与验收](references/cad-conversion.md) 提供可复用的转换决策与检查规则：可见内容和裁剪、可编辑文字、相对图片路径、宽骨架及白导线表达、原生CAD复存与再次渲染、修复型审计的副作用等。

这部分是工作流指导，公开包尚未包含通用整页PDF→DXF转换器，也未使 `build_demo.py` 增加整图DXF输出。执行时需要接入目标项目实际可用的转换实现与CAD工具。随附接头DXF只表示局部通用示意。

转换后的几何通常保持纸面毫米坐标；尺寸文字不自动成为参数化尺寸或实物比例模型。交付DXF时保留其图片资源，明确字体、索引色和线宽近似，以及实际验证过的软件与版本。

## 分享与许可

发布者尚未为本包选择统一开源许可证，本包不自行附加授权条款。第三方依赖仍遵循各自许可。新增素材前核实其来源和分享范围，不把公开可下载的厂家图纸视为可自由重分发。

公开更新前按 [分享检查](references/release-checklist.md#公开分享前) 复查文件、元数据和示例，避免带入实际项目资料。
