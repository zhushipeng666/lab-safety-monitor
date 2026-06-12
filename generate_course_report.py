from __future__ import annotations

import math
import shutil
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.enum.style import WD_STYLE_TYPE
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "课程设计报告模板.docx"
OUT = ROOT / "基于ESP32的实验室环境与设备用电安全监测系统课程设计报告.docx"
ASSETS = ROOT / "report_assets"


TITLE = "基于ESP32的实验室环境与设备用电安全监测系统"
COURSE = "工业互联网"
MAJOR = "测控技术与仪器"
CLASS_NAME = "【请填写班级】"
MEMBERS = "【请填写小组成员】"
STUDENT_IDS = "【请填写学号】"
TEACHER = "邵知宇"
DATE = "2026.06.11"


def font(size: int = 28, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("C:/Windows/Fonts/simsun.ttc"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


FONT_TITLE = font(36, True)
FONT_SUBTITLE = font(24)
FONT_NORMAL = font(22)
FONT_SMALL = font(18)


def rounded_box(draw: ImageDraw.ImageDraw, box, fill, outline, width=3, radius=18):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def centered_text(draw: ImageDraw.ImageDraw, box, text, fnt, fill="#EAF9FF", line_gap=8):
    x1, y1, x2, y2 = box
    lines = text.split("\n")
    heights = []
    widths = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=fnt)
        widths.append(bbox[2] - bbox[0])
        heights.append(bbox[3] - bbox[1])
    total_h = sum(heights) + line_gap * (len(lines) - 1)
    y = y1 + (y2 - y1 - total_h) / 2
    for line, w, h in zip(lines, widths, heights):
        draw.text((x1 + (x2 - x1 - w) / 2, y), line, font=fnt, fill=fill)
        y += h + line_gap


def arrow(draw: ImageDraw.ImageDraw, start, end, fill="#82D8FF", width=4):
    draw.line([start, end], fill=fill, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    length = 16
    spread = math.radians(28)
    p1 = (end[0] - length * math.cos(angle - spread), end[1] - length * math.sin(angle - spread))
    p2 = (end[0] - length * math.cos(angle + spread), end[1] - length * math.sin(angle + spread))
    draw.polygon([end, p1, p2], fill=fill)


def new_canvas(width=1600, height=900):
    img = Image.new("RGB", (width, height), "#071116")
    draw = ImageDraw.Draw(img)
    for y in range(height):
        c = int(10 + 20 * y / height)
        draw.line([(0, y), (width, y)], fill=(5, c, c + 8))
    return img, draw


def save_architecture(path: Path):
    img, draw = new_canvas()
    draw.text((60, 45), "工业互联网四层架构与本系统映射", font=FONT_TITLE, fill="#FFFFFF")
    layers = [
        ("应用层", "Vue前端看板\n运行总览 / 趋势分析 / 负载控制 / 报警中心 / 数据库"),
        ("平台层", "Flask后端 + SQLite\n数据接收 / 历史存储 / 阈值管理 / 报警记录"),
        ("通讯层", "WiFi + HTTP REST\nPOST /api/upload\nGET /api/command /api/settings"),
        ("感知与执行层", "ESP32边缘节点\nDHT / MQ / ACS712 / 继电器 / 蜂鸣器 / OLED / 12V风扇"),
    ]
    y = 140
    colors = [("#12344A", "#56D7FF"), ("#163B30", "#4BF0A0"), ("#3D3020", "#F5BD4F"), ("#3C1F1A", "#FF765C")]
    for i, (name, desc) in enumerate(layers):
        box = (140, y, 1460, y + 140)
        rounded_box(draw, box, colors[i][0], colors[i][1])
        draw.text((185, y + 42), name, font=FONT_TITLE, fill=colors[i][1])
        draw.text((430, y + 26), desc, font=FONT_NORMAL, fill="#EAF9FF")
        if i < len(layers) - 1:
            arrow(draw, (800, y + 150), (800, y + 200), "#A8C8D0", 5)
        y += 185
    img.save(path)


def save_workflow(path: Path):
    img, draw = new_canvas(1600, 860)
    draw.text((60, 45), "系统工作流程", font=FONT_TITLE, fill="#FFFFFF")
    boxes = [
        ((80, 170, 370, 290), "传感器采集\n温湿度/烟雾/电流"),
        ((470, 170, 760, 290), "ESP32处理\n滤波/零点校准/安全判断"),
        ((860, 170, 1150, 290), "HTTP上传\nJSON数据包"),
        ((1250, 170, 1540, 290), "后端入库\nSQLite历史记录"),
        ((1250, 500, 1540, 620), "前端展示\n曲线/报警/控制"),
        ((860, 500, 1150, 620), "用户控制\nON/OFF/阈值修改"),
        ((470, 500, 760, 620), "指令回读\n/api/command"),
        ((80, 500, 370, 620), "执行动作\n继电器/风扇/蜂鸣器/OLED"),
    ]
    for box, label in boxes:
        rounded_box(draw, box, "#11242C", "#61D7FF")
        centered_text(draw, box, label, FONT_NORMAL)
    connections = [
        ((370, 230), (470, 230)), ((760, 230), (860, 230)), ((1150, 230), (1250, 230)),
        ((1395, 290), (1395, 500)), ((1250, 560), (1150, 560)), ((860, 560), (760, 560)),
        ((470, 560), (370, 560)), ((225, 500), (225, 290)),
    ]
    for s, e in connections:
        arrow(draw, s, e)
    draw.text((75, 720), "严重报警：烟雾危险、电流过高、继电器关闭但检测到电流时，ESP32本地立即断开继电器并触发蜂鸣器。", font=FONT_NORMAL, fill="#F8D97A")
    img.save(path)


def save_wiring(path: Path):
    img, draw = new_canvas(1600, 980)
    draw.text((60, 45), "ESP32硬件接线示意图", font=FONT_TITLE, fill="#FFFFFF")
    esp = (620, 170, 980, 690)
    rounded_box(draw, esp, "#102A38", "#56D7FF", 4, 24)
    centered_text(draw, esp, "ESP32\n边缘采集与控制节点", FONT_TITLE)
    modules = [
        ((80, 130, 410, 235), "DHT11\nDATA -> GPIO4", "#42D7FF"),
        ((80, 300, 410, 405), "MQ烟雾\nAO -> GPIO34", "#F5BD4F"),
        ((80, 470, 410, 575), "ACS712\nOUT -> GPIO35", "#F8A65A"),
        ((1190, 130, 1520, 235), "OLED I2C\nSDA21 / SCL22", "#9BE7FF"),
        ((1190, 300, 1520, 405), "继电器\nIN -> GPIO26", "#4BF0A0"),
        ((1190, 470, 1520, 575), "蜂鸣器\nI/O -> GPIO27", "#FF765C"),
        ((1190, 650, 1520, 755), "12V风扇\n由继电器控制", "#BFA4FF"),
    ]
    for box, label, color in modules:
        rounded_box(draw, box, "#111D22", color)
        centered_text(draw, box, label, FONT_NORMAL)
        if box[0] < esp[0]:
            arrow(draw, (box[2], (box[1] + box[3]) // 2), (esp[0], (box[1] + box[3]) // 2), color)
        else:
            arrow(draw, (esp[2], (box[1] + box[3]) // 2), (box[0], (box[1] + box[3]) // 2), color)
    draw.text((90, 820), "注意：MQ与ACS712模拟输出进入ESP32 ADC前应分压；所有模块GND、12V电源负极与ESP32 GND必须共地。", font=FONT_NORMAL, fill="#F8D97A")
    img.save(path)


def save_software(path: Path):
    img, draw = new_canvas(1600, 900)
    draw.text((60, 45), "软件系统组成与数据流", font=FONT_TITLE, fill="#FFFFFF")
    cols = [
        ((80, 150, 420, 690), "ESP32固件", ["采集DHT/MQ/ACS712", "ACS712零点校准", "OLED本地显示", "严重报警本地断电", "HTTP上传/指令回读"], "#56D7FF"),
        ((500, 150, 840, 690), "Flask后端", ["REST API", "阈值配置", "报警判断", "SQLite存储", "控制命令队列"], "#4BF0A0"),
        ((920, 150, 1260, 690), "Vue前端", ["运行总览", "趋势分析", "负载控制", "报警中心", "阈值在线修改"], "#F5BD4F"),
        ((1340, 150, 1540, 690), "SQLite", ["sensor_data", "alarm_records", "settings", "device_commands"], "#FF765C"),
    ]
    for box, title, items, color in cols:
        rounded_box(draw, box, "#111D22", color)
        draw.text((box[0] + 28, box[1] + 28), title, font=FONT_TITLE, fill=color)
        y = box[1] + 110
        for item in items:
            draw.text((box[0] + 34, y), "• " + item, font=FONT_NORMAL, fill="#EAF9FF")
            y += 58
    for s, e in [((420, 420), (500, 420)), ((840, 420), (920, 420)), ((1260, 420), (1340, 420))]:
        arrow(draw, s, e)
    img.save(path)


def save_placeholder(path: Path, title: str, note: str):
    img = Image.new("RGB", (1400, 780), "#F5F7FA")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((50, 50, 1350, 730), radius=28, outline="#81909A", width=5, fill="#FFFFFF")
    dash_y = 120
    for x in range(90, 1310, 50):
        draw.line((x, dash_y, x + 24, dash_y), fill="#9AA8B2", width=3)
    draw.text((110, 210), title, font=font(44, True), fill="#26343D")
    draw.text((110, 320), note, font=font(30), fill="#475862")
    draw.text((110, 540), "请后续替换为实物拍摄照片，建议横向拍摄，画面包含ESP32、传感器、继电器、风扇及OLED。", font=font(24), fill="#6C7A83")
    img.save(path)


def generate_assets() -> dict[str, Path]:
    ASSETS.mkdir(exist_ok=True)
    paths = {
        "architecture": ASSETS / "fig_2_1_architecture.png",
        "workflow": ASSETS / "fig_2_2_workflow.png",
        "wiring": ASSETS / "fig_3_1_wiring.png",
        "software": ASSETS / "fig_4_1_software.png",
        "physical": ASSETS / "fig_5_1_physical_placeholder.png",
        "oled": ASSETS / "fig_5_2_oled_placeholder.png",
    }
    save_architecture(paths["architecture"])
    save_workflow(paths["workflow"])
    save_wiring(paths["wiring"])
    save_software(paths["software"])
    save_placeholder(paths["physical"], "实物整体照片占位", "展示实验室安全监测系统硬件整体连接效果")
    save_placeholder(paths["oled"], "OLED显示效果占位", "展示OLED屏幕显示温湿度、烟雾、电流、继电器状态和IP地址")
    return paths


def set_cell_text(cell, text: str, bold: bool = False):
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(text)
    run.bold = bold
    set_run_font(run)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def set_run_font(run, size=12, bold=None):
    run.font.name = "宋体"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def set_paragraph_font(paragraph, size=12, bold=None):
    for run in paragraph.runs:
        set_run_font(run, size=size, bold=bold)


def add_para(doc: Document, text: str = "", style: str | None = None, align=None):
    p = doc.add_paragraph(style=style)
    if text:
        run = p.add_run(text)
        set_run_font(run, 12)
    if align is not None:
        p.alignment = align
    p.paragraph_format.first_line_indent = Cm(0.74) if style in (None, "Normal") and text else None
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_after = Pt(6)
    return p


def add_heading(doc: Document, text: str, level: int):
    style = "Heading 2" if level == 1 else "Heading 3"
    p = doc.add_paragraph(style=style)
    run = p.add_run(text)
    set_run_font(run, 14 if level == 1 else 12, True)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(8)
    return p


def add_caption(doc: Document, text: str):
    p = add_para(doc, text, align=WD_ALIGN_PARAGRAPH.CENTER)
    for run in p.runs:
        run.italic = False
        run.font.color.rgb = RGBColor(80, 80, 80)
    return p


def add_picture(doc: Document, path: Path, caption: str, width_cm: float = 15.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    add_caption(doc, caption)


def add_table(doc: Document, headers: list[str], rows: list[list[str]], widths: list[float] | None = None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for i, header in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], header, True)
        shade_cell(table.rows[0].cells[i], "D9EAF7")
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], value)
    if widths:
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width)
    doc.add_paragraph()
    return table


def shade_cell(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def delete_element(element):
    parent = element.getparent()
    if parent is not None:
        parent.remove(element)


def truncate_after_paragraph(doc: Document, para_index: int):
    body = doc.element.body
    marker = doc.paragraphs[para_index]._element
    children = list(body)
    marker_index = children.index(marker)
    for element in children[marker_index + 1 :]:
        if element.tag.endswith("sectPr"):
            continue
        body.remove(element)


def replace_cover_text(doc: Document):
    replacements = {
        "题    目：": f"题    目：  {TITLE}",
        "课    程：": f"课    程：           {COURSE}",
        "专    业：": f"专    业：          {MAJOR}",
        "班    级：": f"班    级：            {CLASS_NAME}",
        "小组成员：": f"小组成员：       {MEMBERS}",
        "学    号：": f"学    号：  {STUDENT_IDS}",
        "指导教师：": f"指导教师：             {TEACHER}",
        "完成日期：": f"完成日期：            {DATE}",
    }
    for p in doc.paragraphs:
        text = p.text.strip()
        for key, value in replacements.items():
            if text.startswith(key):
                p.text = value
                set_paragraph_font(p, 14)


def add_report_body(doc: Document, figs: dict[str, Path]):
    add_heading(doc, "1选题背景与设计目标", 1)
    add_heading(doc, "1.1选题背景", 2)
    add_para(doc, "实验室在教学、科研和课程设计过程中经常使用低压风扇、电源模块、传感器、继电器等用电设备。传统管理方式主要依赖人工观察，存在环境参数感知不连续、用电负载状态不透明、异常情况发现不及时等问题。一旦出现烟雾浓度升高、线路异常带电、负载过流或继电器状态与实际电流不一致等情况，若不能及时报警和断电，可能影响实验安全。")
    add_para(doc, "工业互联网强调现场设备感知、网络连接、平台管理和应用服务的闭环。本课题以实验室环境与设备用电安全为对象，设计并实现一套基于ESP32边缘节点的监测系统，将温湿度、烟雾、电流、继电器和风扇状态通过WiFi上传到本地平台，并通过Web前端进行实时展示、趋势分析、阈值修改和负载控制。该选题贴合课程对感知层、通讯层、平台层和应用层完整架构的要求，也具有较强的工程实践意义。")
    add_heading(doc, "1.2设计目标", 2)
    goals = [
        "完成实验室环境参数采集，包括温度、湿度和烟雾模拟量采集。",
        "完成设备用电状态监测，包括ACS712电流采集、12V风扇运行状态判断和继电器控制。",
        "实现ESP32通过WiFi与后端平台通信，周期性上传数据并获取控制指令。",
        "建立Flask后端与SQLite数据库，实现实时数据、历史数据、报警记录、阈值配置和控制命令管理。",
        "开发Vue前端看板，实现运行总览、趋势分析、负载控制、报警中心、数据库展示和阈值在线修改。",
        "实现本地安全保护逻辑，当烟雾危险、电流过高、继电器关闭但检测到电流时，ESP32本地立即断开继电器并触发蜂鸣器报警。",
        "增加OLED本地显示，使系统脱离电脑页面时仍可查看关键运行状态。"
    ]
    for item in goals:
        add_para(doc, item)

    add_heading(doc, "2系统总体设计方案", 1)
    add_heading(doc, "2.1基本架构", 2)
    add_para(doc, "系统按照工业互联网应用实施的基本架构划分为感知与执行层、通讯层、平台层和应用层。感知与执行层由ESP32、DHT11、MQ烟雾传感器、ACS712电流模块、继电器、蜂鸣器、OLED和12V风扇组成；通讯层采用WiFi和HTTP REST接口；平台层采用Flask后端与SQLite数据库；应用层采用Vue前端大屏，实现监测、分析和控制。")
    add_picture(doc, figs["architecture"], "图2-1 系统总体架构图")
    add_para(doc, "感知层负责采集实验室环境与负载状态，ESP32作为边缘控制器完成数据读取、零点校准、异常判断和本地保护。通讯层负责将JSON格式数据上传至后端，并从后端轮询控制命令与阈值配置。平台层负责数据持久化、报警判定、统计计算和接口服务。应用层提供可视化界面，使用户能够直观看到数据曲线、报警记录和负载控制状态。")
    add_heading(doc, "2.2系统工作流程", 2)
    add_para(doc, "系统运行后，ESP32首先初始化传感器、OLED、继电器和WiFi，并对ACS712进行零点校准。随后每隔固定周期采集温湿度、烟雾、电流和继电器状态，经过必要的滤波与安全判断后上传至后端。后端写入数据库并生成报警记录；前端以1秒为周期请求最新数据、历史数据、统计数据和报警记录，并绘制多轴趋势曲线。用户在前端点击风扇开关或修改阈值后，后端保存命令或配置，ESP32再通过轮询接口同步执行。")
    add_picture(doc, figs["workflow"], "图2-2 系统工作流程图")

    add_heading(doc, "3硬件技术实现", 1)
    add_heading(doc, "3.1硬件电路组成", 2)
    add_para(doc, "本系统硬件由ESP32开发板、DHT11温湿度传感器、MQ烟雾传感器、ACS712电流传感器、继电器模块、12V风扇、蜂鸣器、0.96英寸I2C OLED显示屏以及若干分压电阻和连接线组成。ESP32承担数据采集、联网通信与控制输出；传感器采集环境与负载数据；继电器负责控制风扇供电；蜂鸣器负责现场报警；OLED负责本地显示关键状态。")
    add_table(doc, ["模块", "型号/类型", "功能", "数据类型"], [
        ["主控制器", "ESP32", "采集、联网、控制、边缘保护", "数字/模拟综合"],
        ["温湿度传感器", "DHT11", "采集实验室温湿度", "数字量"],
        ["烟雾传感器", "MQ系列模拟输出", "检测烟雾浓度变化", "模拟量ADC"],
        ["电流传感器", "ACS712 5A", "检测风扇负载电流", "模拟量ADC"],
        ["继电器模块", "高电平触发", "控制12V风扇通断", "数字输出"],
        ["蜂鸣器", "有源蜂鸣器模块", "危险/告警本地提示", "数字输出"],
        ["OLED显示屏", "SSD1306 I2C 128×64", "显示温湿度、烟雾、电流、IP和报警等级", "I2C"],
    ], [3, 3.4, 6.6, 3])
    add_picture(doc, figs["wiring"], "图3-1 硬件接线示意图")
    add_heading(doc, "3.2主控制器与引脚分配", 2)
    add_para(doc, "ESP32具有WiFi通信能力和多路ADC输入，适合作为课程设计中的边缘采集节点。相比Arduino UNO加ESP8266的双板方案，ESP32可以在单板上同时完成数据采集、网络通信和控制输出，减少串口转发与电平匹配带来的不稳定因素。")
    add_table(doc, ["功能", "模块端口", "ESP32引脚", "说明"], [
        ["温湿度", "DHT DATA", "GPIO4", "DHT11数字通信"],
        ["烟雾", "MQ AO", "GPIO34", "ADC输入，需注意0-3.3V范围"],
        ["电流", "ACS712 OUT", "GPIO35", "ADC输入，使用零点校准"],
        ["继电器", "Relay IN", "GPIO26", "高电平触发，控制风扇"],
        ["蜂鸣器", "Buzzer I/O", "GPIO27", "本地报警"],
        ["OLED", "SDA/SCL", "GPIO21/GPIO22", "I2C通信"],
    ], [3.2, 3.8, 3.2, 6])
    add_heading(doc, "3.3传感器与执行机构设计", 2)
    add_para(doc, "DHT11用于采集温度和湿度，适合课程设计场景下的环境监测。MQ烟雾传感器输出模拟电压，ESP32通过GPIO34读取ADC值，并在固件中进行多次采样平均和轻量指数滤波。ACS712用于检测风扇电流，系统开机时先断开继电器进行零点校准，之后直接输出经死区处理的即时电流值，以保证风扇开关状态变化能够迅速反映到前端。")
    add_para(doc, "继电器模块采用高电平触发方式，GPIO26输出高电平时继电器吸合，风扇供电；输出低电平时风扇断电。负载侧采用COM与NO端接线，使默认状态下风扇断电，符合安全优先原则。蜂鸣器由GPIO27驱动，危险报警时持续鸣响，普通告警时短促提示。OLED使用I2C接口，显示温湿度、MQ值、电流、继电器状态、报警等级和IP地址。")
    add_heading(doc, "3.4安全保护与电气注意事项", 2)
    add_para(doc, "系统对三类严重风险进行本地断电保护：一是烟雾值超过危险阈值；二是风扇电流超过过流阈值；三是继电器关闭但仍检测到电流。上述情况不依赖前端或后端命令，ESP32在本地立即断开继电器并驱动蜂鸣器报警，提高系统安全性。")
    add_para(doc, "硬件接线时，MQ和ACS712若采用5V供电，其模拟输出进入ESP32前必须保证不超过3.3V。系统当前使用5.1kΩ与5.1kΩ组成的分压思路，ESP32端读取电压约为传感器输出的一半。所有模块GND、12V电源负极和ESP32 GND必须共地，否则电流与烟雾采样会出现明显漂移。")

    add_heading(doc, "4软件技术实现", 1)
    add_heading(doc, "4.1开发平台与软件架构", 2)
    add_para(doc, "系统软件分为ESP32固件、Flask后端、SQLite数据库和Vue前端四部分。ESP32固件在Arduino IDE环境下开发，主要负责采集、控制和本地保护；后端采用Python Flask提供REST API；数据库采用SQLite，便于课程设计部署和演示；前端采用Vue与ECharts实现实时看板和趋势曲线。")
    add_picture(doc, figs["software"], "图4-1 软件系统组成与数据流图")
    add_heading(doc, "4.2 ESP32固件程序设计", 2)
    add_para(doc, "ESP32固件主要包括WiFi连接、传感器采集、OLED显示、蜂鸣器控制、继电器控制、HTTP上传、命令轮询和阈值同步等功能。固件周期性执行uploadSample函数，将采集数据封装为JSON并提交至后端。为了兼顾稳定性和灵敏度，温湿度与烟雾采用轻量滤波，电流不做滤波，仅保留零点校准和0.08A死区清零。")
    add_para(doc, "关键控制逻辑如下：当系统检测到危险烟雾、过流或异常带电时，shouldCutPower函数返回true，ESP32立刻执行writeRelay(false)，同时将继电器状态、报警等级和风扇状态上传到平台。")
    add_para(doc, "核心伪代码：采集温湿度、烟雾和电流；计算风扇状态；若满足严重风险条件则断开继电器；根据报警等级驱动蜂鸣器；刷新OLED；上传JSON数据至/api/upload；定期读取/api/command和/api/settings。")
    add_heading(doc, "4.3后端平台与数据库设计", 2)
    add_para(doc, "后端采用Flask实现轻量级工业互联网平台服务。ESP32通过POST /api/upload上传数据，前端通过GET接口获取最新数据、历史数据、统计数据、报警记录和阈值配置。用户控制风扇时，前端向/api/control提交ON或OFF命令，ESP32再通过/api/command读取并执行。")
    add_table(doc, ["接口", "方法", "功能"], [
        ["/api/upload", "POST", "ESP32上传温湿度、烟雾、电流、继电器和报警状态"],
        ["/api/latest", "GET", "获取最新一条采样数据"],
        ["/api/history", "GET", "获取历史采样数据并用于趋势曲线"],
        ["/api/alarms", "GET", "获取报警记录"],
        ["/api/control", "POST", "前端下发继电器ON/OFF控制命令"],
        ["/api/command", "GET", "ESP32读取待执行控制命令"],
        ["/api/settings", "GET/POST", "读取或修改阈值配置"],
        ["/api/stats", "GET", "统计运行时间与能耗估算"],
    ], [4, 2.2, 10])
    add_para(doc, "数据库包含sensor_data、alarm_records、settings和device_commands四张表，分别用于保存采样数据、报警记录、阈值配置和待执行控制命令。后端在接收数据后会计算功率、判断风扇状态，并根据阈值生成报警记录。")
    add_table(doc, ["数据表", "主要字段", "作用"], [
        ["sensor_data", "temperature、humidity、smoke、current、voltage、power、relay、alarm、fan_status", "保存实时与历史采样数据"],
        ["alarm_records", "alarm_type、alarm_level、alarm_message、created_at", "保存报警类型、级别和时间"],
        ["settings", "key、value", "保存温度、湿度、烟雾、电流、离线时间等阈值"],
        ["device_commands", "device_id、command、executed、created_at", "保存前端下发给ESP32的控制命令"],
    ], [3.4, 8.6, 4.2])
    add_heading(doc, "4.4前端看板设计", 2)
    add_para(doc, "前端采用Vue开发，界面分为运行总览、趋势分析、负载控制、报警中心和数据库等功能窗口。运行总览展示当前温湿度、烟雾、电流、风扇状态和风险评分；趋势分析使用ECharts绘制多轴曲线，分别显示温湿度、烟雾ADC和电流A；负载控制提供风扇开关按钮；报警中心显示危险、告警和提醒记录；配置区域允许用户随时修改阈值。")
    add_para(doc, "为避免曲线因量纲差异而难以观察，前端对烟雾ADC和电流A使用独立坐标轴，并对最近30次采样进行动态取景，使曲线不会全部挤在图表上部。阈值输入框采用编辑态保护，用户删除或修改数值时不会被后台轮询立即覆盖，保存后再同步到后端数据库。")
    add_heading(doc, "4.5成本核算", 2)
    add_table(doc, ["元器件/软件", "数量", "参考单价（元）", "小计（元）", "说明"], [
        ["ESP32开发板", "1", "25", "25", "主控制器，含WiFi"],
        ["DHT11温湿度传感器", "1", "5", "5", "环境温湿度采集"],
        ["MQ烟雾传感器模块", "1", "10", "10", "烟雾模拟量采集"],
        ["ACS712电流传感器", "1", "8", "8", "风扇电流检测"],
        ["继电器模块", "1", "5", "5", "12V风扇通断控制"],
        ["12V风扇", "1", "10", "10", "负载与演示对象"],
        ["OLED显示屏", "1", "10", "10", "本地状态显示"],
        ["蜂鸣器模块", "1", "3", "3", "本地报警"],
        ["电阻、杜邦线、面包板等", "1批", "10", "10", "连接与分压"],
        ["Flask、Vue、SQLite", "1套", "0", "0", "开源软件"],
        ["合计", "-", "-", "约86", "实际价格以购买记录为准"],
    ], [4.2, 1.6, 2.5, 2.2, 6])

    add_heading(doc, "5效果展示", 1)
    add_para(doc, "系统完成后可以实现实验室环境与风扇负载的闭环监测。ESP32持续上传温湿度、烟雾、电流和继电器状态；后端保存数据并生成报警记录；前端实时展示最新数据与历史曲线；用户可以通过前端开关风扇并修改阈值；OLED显示屏可在现场展示运行状态。")
    add_picture(doc, figs["physical"], "图5-1 实物整体连接效果图（请替换为现场实拍）")
    add_picture(doc, figs["oled"], "图5-2 OLED本地显示效果图（请替换为现场实拍）")
    add_para(doc, "前端页面建议补充截图：运行总览页面、趋势分析页面、负载控制页面、报警中心页面和阈值设置页面。若提交前需要更完整的图文材料，可在系统启动后使用浏览器截图替换本节占位说明。")
    add_table(doc, ["测试项目", "预期现象", "当前实现情况"], [
        ["温湿度采集", "前端与OLED显示温湿度", "已实现"],
        ["烟雾检测", "MQ值升高时前端趋势变化并触发提醒/危险", "已实现"],
        ["风扇控制", "前端按钮可控制继电器与风扇", "已实现"],
        ["电流检测", "关闭为0A，开启约0.3A，过流时报警", "已实现"],
        ["严重报警断电", "烟雾危险、过流、异常带电时本地断电", "已实现"],
        ["阈值在线修改", "前端修改后后端保存，ESP32同步", "已实现"],
        ["历史曲线", "显示最近30次采样趋势", "已实现"],
    ], [4, 7.5, 4])

    add_heading(doc, "6小组分工", 1)
    add_para(doc, "小组成员：【请填写小组成员】。")
    add_table(doc, ["成员", "主要分工", "具体工作"], [
        ["【成员1】", "总体方案与后端开发", "需求分析、系统架构、Flask接口、SQLite数据库、报警逻辑"],
        ["【成员2】", "硬件搭建与ESP32固件", "传感器接线、继电器与风扇控制、OLED显示、断电保护、现场调试"],
        ["【成员3】", "前端页面与报告整理", "Vue看板、趋势曲线、阈值设置、效果截图、报告排版"],
        ["共同完成", "联调与验收", "功能测试、故障排查、答辩演示与课程设计报告撰写"],
    ], [3, 4, 10])

    add_heading(doc, "7总结体会", 1)
    add_para(doc, "本次课程设计围绕实验室环境与设备用电安全监测展开，从硬件接线、传感器采集、边缘控制、网络通信、后端平台、数据库存储到前端可视化，完整实践了工业互联网系统从现场层到应用层的实现过程。相比单纯完成某一个传感器采集，本系统更强调多源数据融合、远程控制、报警记录和安全保护闭环，能够体现工业互联网技术在安全监测场景中的应用价值。")
    add_para(doc, "在硬件调试过程中，MQ与ACS712模拟量接入ESP32时需要重点考虑ADC电压范围、分压、共地和零点漂移问题。特别是ACS712电流模块，如果直接按固定2.5V零点计算，关闭风扇时可能出现虚假电流。通过开机零点校准和死区清零后，关闭风扇可稳定显示0A，开启风扇约0.3A，数据更加可信。")
    add_para(doc, "在软件开发过程中，前后端与ESP32之间的状态同步是一个关键问题。例如前端手动关闭风扇后，如果后端仍存在旧命令或前端被旧采样覆盖，会出现状态回弹。通过命令覆盖机制、前端待确认状态和ESP32严格解析命令内容，系统最终实现了较稳定的控制闭环。")
    add_para(doc, "通过本次课程设计，我们加深了对工业互联网分层架构、物联网通信、数据库管理、Web可视化和嵌入式控制的理解，也认识到工程系统需要在安全性、实时性、稳定性和用户体验之间不断权衡。后续可继续增加外壳结构、更多传感器、移动端通知、数据导出和云端部署功能，使系统进一步接近实际实验室安全管理应用。")


def main():
    if not TEMPLATE.exists():
        raise FileNotFoundError(TEMPLATE)
    figs = generate_assets()
    shutil.copyfile(TEMPLATE, OUT)
    doc = Document(str(OUT))
    replace_cover_text(doc)
    # Keep cover, total catalog, assignment section, and second-part title page.
    truncate_after_paragraph(doc, 108)
    add_report_body(doc, figs)
    doc.save(str(OUT))
    print(OUT)


if __name__ == "__main__":
    main()
