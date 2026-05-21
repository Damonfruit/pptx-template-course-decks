from __future__ import annotations

import argparse
import json
import re
import shutil
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from lxml import etree


NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
    "cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties",
    "dc": "http://purl.org/dc/elements/1.1/",
    "dcterms": "http://purl.org/dc/terms/",
}

A = f"{{{NS['a']}}}"
CP = f"{{{NS['cp']}}}"
DC = f"{{{NS['dc']}}}"
DCTERMS = f"{{{NS['dcterms']}}}"


def clean_filename(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "，", name).strip()


def shorten(text: str, limit: int = 58) -> str:
    text = re.sub(r"\s+", " ", str(text).strip())
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def bullets(items: list[str], limit: int = 4, item_len: int = 52) -> str:
    return "\n".join(f"• {shorten(item, item_len)}" for item in items[:limit])


def compact(items: list[str], sep: str = "；", limit: int = 96) -> str:
    values = [str(item).strip("。；; ") for item in items if str(item).strip()]
    return shorten(sep.join(values), limit)


def lesson_header(lesson: dict, course_title: str) -> str:
    title = lesson["title"]
    short = title.split("：", 1)[-1] if "：" in title else title
    return f"{course_title}｜{shorten(short, 18)}"


def section_title(section: dict) -> str:
    title = section.get("title", "")
    title = re.sub(r"^\d+\.\s*", "", title)
    return shorten(title, 20)


def section_points(section: dict, count: int = 3) -> list[str]:
    return [shorten(x, 44) for x in section.get("bullets", [])[:count]]


def pad_replacements(body: list[str], total_count: int, slide_no: int, school: str, motto: str) -> list[str]:
    if slide_no == 1:
        result = body[:total_count]
        return result + [""] * (total_count - len(result))
    footer = [school, motto, str(slide_no)]
    body_slots = max(total_count - 6, 0)
    content = body[: 3 + body_slots]
    if len(content) < 3 + body_slots:
        content.extend([""] * (3 + body_slots - len(content)))
    return content[: 3 + body_slots] + footer


def build_slide_texts(lesson: dict, lessons: list[dict], course_title: str, teacher: str, school: str) -> dict[int, list[str]]:
    no = lesson["no"]
    title = lesson["title"]
    sections = lesson.get("sections", [])
    objectives = lesson.get("objectives", [])
    key_points = lesson.get("key_points", [])
    difficult_points = lesson.get("difficult_points", [])
    case = lesson.get("case", "")
    link = lesson.get("link", "")
    homework = lesson.get("homework", [])
    header = lesson_header(lesson, course_title)

    prev = lessons[no - 2] if no > 1 else None
    prev_title = prev["title"] if prev else "课程导入与专业背景"
    prev_points = (
        prev.get("key_points", []) + [s["title"] for s in prev.get("sections", [])]
        if prev
        else ["本课程强调任务导向学习", "先理解对象，再选择方法", "结果要回到专业场景解释", "知识点之间要形成连续主线"]
    )
    prev_points = (prev_points + ["联系本讲内容形成完整知识链"])[:4]
    sections = sections or [{"title": "核心内容", "bullets": ["围绕课程主题组织本讲内容。"]}]

    s1 = [
        f"《{course_title}》",
        shorten(title, 34),
        school,
        teacher,
    ]
    s2 = [
        "知识回顾",
        header,
        "先把上一讲或已有经验接上，再进入本讲新内容。",
        f"主题：{shorten(prev_title, 22)}\n这一页帮助学生把旧知识和本讲任务连接起来。",
        "回顾要点 1",
        shorten(prev_points[0], 48),
        "回顾要点 2",
        shorten(prev_points[1], 48),
        "回顾要点 3",
        shorten(prev_points[2], 48),
        "回顾要点 4",
        shorten(prev_points[3], 48),
    ]
    s3 = [
        "学习目标",
        header,
        f"本次课围绕《{shorten(title, 30)}》展开，强调概念、方法与专业场景的联系。",
        "课程信息",
        f"课程：{course_title}\n主题：{shorten(title, 24)}\n课时：2学时",
        "授课安排",
        f"第{no}讲｜理论课\n教师：{teacher}\n学校：{school}",
        "课堂导向",
        f"重点：{compact(key_points, limit=70)}\n难点：{compact(difficult_points, limit=70)}",
    ]
    s4 = [
        "学习目标",
        header,
        "本节课按“看懂问题—理解方法—完成简单应用—解释结果”的路径推进。",
        "目标拆解",
        "建议按“概念理解、方法掌握、工程应用、规范意识”四个层次检查是否真正学会。",
        bullets(objectives, limit=4, item_len=52),
        "课堂达成标准",
        "课堂结束时至少应达到下面三类结果，而不是只记住若干名词。",
        "概念理解：能说清本讲核心名词、流程或模型输出。",
        "方法掌握：能复述基本步骤，并知道参数或数据条件的影响。",
        "工程应用：能结合专业场景解释结果与局限。",
    ]
    s5 = [
        "学习目标",
        header,
        "重点抓方法能否落地，难点放在容易混淆的概念、参数和现场判断条件上。",
        "教学重点",
        compact(key_points, limit=90),
        "教学难点",
        compact(difficult_points, limit=90),
        "突破方法",
        "采用案例图像、流程图、课堂提问和小任务，把抽象内容转化为可观察、可操作、可解释的步骤。",
    ]

    case_title = shorten(case.split("，")[0].split("、")[0] if case else "课程案例", 24)
    s6 = [
        "实践案例",
        header,
        f"通过《{case_title}》理解本讲方法在专业应用中的作用。",
        "案例主题",
        f"{shorten(case or '结合一个真实教学或工程案例组织讲解。', 72)}\n【图片占位：案例现场、数据或结果图】",
        "案例要点",
        bullets([
            "从实际问题出发，先判断数据是否适合本讲方法。",
            "观察输入、输出和误差，不只看最终截图。",
            "把结果放回专业业务中解释其价值与局限。"
        ], limit=3, item_len=52),
        "课堂落点",
        shorten(link or "把方法结果转化为专业判断：发现什么、依据是什么、可能错在哪里。", 100),
    ]

    stage_names = [section_title(s) for s in sections[:3]]
    s7 = [
        "教学流程",
        header,
        "课堂按“导入/回顾—方法讲解—案例演示—练习反馈—小结迁移”推进。",
        "阶段1\n复习与导入",
        f"阶段2\n{stage_names[0]}",
        f"阶段3\n{stage_names[1] if len(stage_names) > 1 else '方法展开'}",
        f"阶段4\n{stage_names[2] if len(stage_names) > 2 else '案例应用'}",
        "阶段5\n课堂小结",
        "资源提示",
        "建议资源：教材相关章节；示例代码；课程图像或案例数据；必要时补充视频或实验结果。",
    ]

    sec1 = sections[0]
    sec1_pts = section_points(sec1, 4)
    s8 = [
        "知识展开",
        header,
        "教学阶段 1｜约8分钟",
        "阶段任务",
        bullets([
            f"用问题导入：{section_title(sec1)}",
            "让学生先说已有理解，再补充关键概念。",
            "通过一张图或一个结果引出本讲方法。"
        ], limit=3, item_len=56),
        "本阶段建议教学节奏",
        "1. 情境引入",
        "2. 概念拆解",
        "3. 方法演示",
        "4. 互动回收",
    ]
    s9 = [
        "知识展开",
        header,
        f"本阶段先抓《{section_title(sec1)}》，再联系专业场景说明它解决什么问题。",
        "知识地图",
        "建议边讲边追问“它是什么、怎么做、适合什么数据、结果如何解释”。",
        "核心概念",
        sec1_pts[0] if len(sec1_pts) > 0 else "从输入数据开始理解问题。",
        "方法线索",
        sec1_pts[1] if len(sec1_pts) > 1 else "把处理流程拆成若干可观察步骤。",
        "工程场景",
        sec1_pts[2] if len(sec1_pts) > 2 else "联系实际任务或行业场景。",
        "误区提醒",
        sec1_pts[3] if len(sec1_pts) > 3 else "不要只看效果图，要解释条件和局限。",
    ]

    question = homework[0] if homework else f"结合专业场景，说明《{section_title(sec1)}》可以解决什么问题。"
    s10 = [
        "课堂练习/思考题",
        header,
        "以问题驱动学生参与，再回扣概念、方法和工程解释。",
        "课堂提问",
        shorten(question, 90),
        "提示 1",
        "先说明输入数据是什么：图像、视频、文档、图表还是其他数据。",
        "提示 2",
        f"再说明使用了本讲哪个方法：{compact(key_points, limit=42)}。",
        "提示 3",
        "最后说明输出结果能支持什么专业判断。",
        "提示 4",
        "要求：先给判断，再说理由，并指出可能的误差来源。",
    ]
    s11 = [
        "课堂练习/思考题",
        header,
        "结合工程或生活场景做随堂判断，不只记结论，更要说出依据。",
        "参考解析",
        shorten(question, 90),
        "解析 1",
        f"答案不唯一，关键是把任务、数据和方法对应起来：{compact(key_points, limit=44)}。",
        "解析 2",
        "如果结果不好，优先检查数据质量、阈值、参数或方法适用条件。",
        "解析 3",
        "不要只说“做出来了”，还要说明误差、局限和使用风险。",
        "解析 4",
        "迁移：换一个场景，再按同样思路分析一次。",
    ]
    s12 = [
        "知识梳理",
        header,
        "这四个卡片对应本讲最需要带走的关键知识点。",
        "要点 1",
        shorten(key_points[0] if key_points else section_title(sections[0]), 46),
        "要点 2",
        shorten(key_points[1] if len(key_points) > 1 else section_title(sections[0]), 46),
        "要点 3",
        shorten(key_points[2] if len(key_points) > 2 else section_title(sections[0]), 46),
        "要点 4",
        shorten("结果解释：结合专业场景说明价值、条件和局限。", 60),
    ]
    s13 = [
        "方法流程",
        header,
        "按“明确对象—选择方法—完成处理—解释结果”的顺序理解本讲内容。",
        "1",
        f"先明确对象：{section_title(sections[0])}",
        "2",
        f"抓住方法：{section_title(sections[1]) if len(sections) > 1 else compact(key_points, limit=30)}",
        "3",
        f"完成迁移：{section_title(sections[2]) if len(sections) > 2 else '面向专业场景解释结果'}",
    ]
    s14 = [
        "工程应用",
        header,
        "把抽象概念放回实际场景中理解，避免只背定义。",
        "概念抓手",
        f"重点：{compact(key_points, limit=72)}\n难点：{compact(difficult_points, limit=72)}",
        "应用补充",
        shorten(link or case or "结合课程场景进行综合表达。", 120),
    ]
    s15 = [
        "课堂练习/思考题",
        header,
        "结合实际场景做迁移训练，把本讲方法落到可提交的小任务中。",
        "迁移训练",
        shorten(homework[1] if len(homework) > 1 else question, 92),
        "提示 1",
        "可从课堂案例、实验任务或专业问题中选场景。",
        "提示 2",
        "要说明数据来源、处理步骤、关键参数和输出结果。",
        "提示 3",
        "再说如果数据质量差或方法不匹配，会带来什么后果。",
        "提示 4",
        "尽量使用本讲术语回答，并保留截图或实验记录。",
    ]

    return {
        1: s1,
        2: s2,
        3: s3,
        4: s4,
        5: s5,
        6: s6,
        7: s7,
        8: s8,
        9: s9,
        10: s10,
        11: s11,
        12: s12,
        13: s13,
        14: s14,
        15: s15,
    }


def build_notes(lesson: dict, slide_texts: dict[int, list[str]]) -> dict[int, str]:
    notes = {}
    for slide_no, texts in slide_texts.items():
        title = texts[0] if texts else ""
        body = "\n".join(
            t
            for t in texts[1:]
            if t and t not in {"河南科技大学", "明德  博学  日新  笃行", str(slide_no)}
        )
        notes[slide_no] = (
            f"第{lesson['no']}讲：{lesson['title']}\n"
            f"本页主题：{title}\n"
            f"授课提示：先用学生能理解的场景导入，再解释概念或步骤，最后回到课程应用。\n"
            f"页面要点：\n{body}"
        )
    return notes


def text_shapes(root: etree._Element) -> list[etree._Element]:
    return root.xpath(".//p:sp[.//a:t]", namespaces=NS)


def set_shape_text(shape: etree._Element, text: str) -> None:
    tx_body = shape.find("p:txBody", namespaces=NS)
    if tx_body is None:
        return

    old_paras = tx_body.findall("a:p", namespaces=NS)
    base_para = old_paras[0] if old_paras else etree.Element(f"{A}p")
    base_ppr = base_para.find("a:pPr", namespaces=NS)
    base_run = base_para.find("a:r", namespaces=NS)
    base_rpr = base_run.find("a:rPr", namespaces=NS) if base_run is not None else None
    base_end = base_para.find("a:endParaRPr", namespaces=NS)

    for para in old_paras:
        tx_body.remove(para)

    lines = str(text).splitlines() or [""]
    for line in lines:
        para = etree.Element(f"{A}p")
        if base_ppr is not None:
            para.append(deepcopy(base_ppr))
        run = etree.Element(f"{A}r")
        if base_rpr is not None:
            run.append(deepcopy(base_rpr))
        text_node = etree.Element(f"{A}t")
        if line != line.strip():
            text_node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        text_node.text = line
        run.append(text_node)
        para.append(run)
        if base_end is not None:
            para.append(deepcopy(base_end))
        tx_body.append(para)


def replace_texts(xml_bytes: bytes, replacements: list[str]) -> bytes:
    parser = etree.XMLParser(remove_blank_text=False)
    root = etree.fromstring(xml_bytes, parser)
    shapes = text_shapes(root)
    for idx, shape in enumerate(shapes):
        set_shape_text(shape, replacements[idx] if idx < len(replacements) else "")
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")


def trim_presentation_xml(xml_bytes: bytes, slide_count: int) -> bytes:
    parser = etree.XMLParser(remove_blank_text=False)
    root = etree.fromstring(xml_bytes, parser)
    sld_id_lst = root.find("p:sldIdLst", namespaces=NS)
    if sld_id_lst is not None:
        ids = sld_id_lst.findall("p:sldId", namespaces=NS)
        for node in ids[slide_count:]:
            sld_id_lst.remove(node)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")


def trim_presentation_rels(xml_bytes: bytes, slide_count: int) -> bytes:
    parser = etree.XMLParser(remove_blank_text=False)
    root = etree.fromstring(xml_bytes, parser)
    for rel in list(root.findall("rel:Relationship", namespaces=NS)):
        target = rel.get("Target", "")
        match = re.search(r"slides/slide(\d+)\.xml$", target)
        if match and int(match.group(1)) > slide_count:
            root.remove(rel)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")


def trim_content_types(xml_bytes: bytes, slide_count: int) -> bytes:
    parser = etree.XMLParser(remove_blank_text=False)
    root = etree.fromstring(xml_bytes, parser)
    for override in list(root.findall("ct:Override", namespaces=NS)):
        part = override.get("PartName", "")
        slide_match = re.search(r"/ppt/slides/slide(\d+)\.xml$", part)
        notes_match = re.search(r"/ppt/notesSlides/notesSlide(\d+)\.xml$", part)
        if (slide_match and int(slide_match.group(1)) > slide_count) or (
            notes_match and int(notes_match.group(1)) > slide_count
        ):
            root.remove(override)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")


def update_app_props(xml_bytes: bytes, slide_count: int) -> bytes:
    parser = etree.XMLParser(remove_blank_text=False)
    root = etree.fromstring(xml_bytes, parser)
    ns = {"ep": "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"}
    slides = root.find("ep:Slides", namespaces=ns)
    if slides is not None:
        slides.text = str(slide_count)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")


def update_core_props(xml_bytes: bytes, title: str, teacher: str) -> bytes:
    parser = etree.XMLParser(remove_blank_text=False)
    root = etree.fromstring(xml_bytes, parser)
    for tag, value in {
        f"{DC}title": title,
        f"{DC}creator": teacher,
        f"{CP}lastModifiedBy": "Codex",
    }.items():
        node = root.find(tag)
        if node is not None:
            node.text = value
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    for tag in (f"{DCTERMS}created", f"{DCTERMS}modified"):
        node = root.find(tag)
        if node is not None:
            node.text = now
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")


def slide_number_from_name(name: str, prefix: str) -> int | None:
    pattern = rf"{re.escape(prefix)}(\d+)\.xml(?:\.rels)?$"
    match = re.search(pattern, name)
    return int(match.group(1)) if match else None


def should_skip_entry(name: str, slide_count: int) -> bool:
    checks = [
        ("ppt/slides/slide", "slide"),
        ("ppt/slides/_rels/slide", "slide"),
        ("ppt/notesSlides/notesSlide", "notesSlide"),
        ("ppt/notesSlides/_rels/notesSlide", "notesSlide"),
    ]
    for starts, prefix in checks:
        if name.startswith(starts):
            num = slide_number_from_name(name, prefix)
            if num is not None and num > slide_count:
                return True
    return False


def write_lesson_pptx(
    template: Path,
    output: Path,
    lesson: dict,
    lessons: list[dict],
    course_title: str,
    teacher: str,
    school: str,
    motto: str,
    slide_count: int,
) -> None:
    slide_text_map = build_slide_texts(lesson, lessons, course_title, teacher, school)
    notes_map = build_notes(lesson, slide_text_map)

    with ZipFile(template, "r") as src, ZipFile(output, "w", ZIP_DEFLATED) as dst:
        for item in src.infolist():
            name = item.filename
            if should_skip_entry(name, slide_count):
                continue

            data = src.read(name)
            if name == "ppt/presentation.xml":
                data = trim_presentation_xml(data, slide_count)
            elif name == "ppt/_rels/presentation.xml.rels":
                data = trim_presentation_rels(data, slide_count)
            elif name == "[Content_Types].xml":
                data = trim_content_types(data, slide_count)
            elif name == "docProps/app.xml":
                data = update_app_props(data, slide_count)
            elif name == "docProps/core.xml":
                data = update_core_props(data, lesson["title"], teacher)
            else:
                slide_match = re.search(r"ppt/slides/slide(\d+)\.xml$", name)
                notes_match = re.search(r"ppt/notesSlides/notesSlide(\d+)\.xml$", name)
                if slide_match:
                    slide_no = int(slide_match.group(1))
                    replacements = slide_text_map.get(slide_no, [])
                    if replacements:
                        root = etree.fromstring(data)
                        count = len(text_shapes(root))
                        replacements = pad_replacements(replacements, count, slide_no, school, motto)
                        data = replace_texts(data, replacements)
                elif notes_match:
                    slide_no = int(notes_match.group(1))
                    note = notes_map.get(slide_no, "")
                    if note:
                        root = etree.fromstring(data)
                        count = len(text_shapes(root))
                        replacements = [note] + [""] * max(count - 1, 0)
                        data = replace_texts(data, replacements)
            dst.writestr(item, data)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate course lecture decks by reusing a real PPTX template package.")
    parser.add_argument("--template", required=True, help="Path to the source PPTX template.")
    parser.add_argument("--data", required=True, help="Path to the course JSON file.")
    parser.add_argument("--output-dir", required=True, help="Directory for generated PPTX files.")
    parser.add_argument("--course-name", help="Override course title shown in covers and headers.")
    parser.add_argument("--teacher", default="任课教师", help="Teacher name used on cover/core properties.")
    parser.add_argument("--school", default="学校或学院", help="School or college name used on cover/footer.")
    parser.add_argument("--motto", default="明德  博学  日新  笃行", help="Footer motto text.")
    parser.add_argument("--slide-count", type=int, default=15, help="Number of kept slides from the source template.")
    parser.add_argument("--template-copy-name", default="source-template.pptx", help="Filename for the copied source template in the output _template_source folder.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    template = Path(args.template).resolve()
    data_json = Path(args.data).resolve()
    output_dir = Path(args.output_dir).resolve()

    if not template.exists():
        raise FileNotFoundError(f"Template not found: {template}")
    if not data_json.exists():
        raise FileNotFoundError(f"Course data JSON not found: {data_json}")

    output_dir.mkdir(parents=True, exist_ok=True)
    for old in output_dir.glob("*.pptx"):
        old.unlink()

    data = json.loads(data_json.read_text(encoding="utf-8"))
    course_title = args.course_name or data.get("course", {}).get("title") or "课程名称"
    lessons = data["lessons"]

    for lesson in lessons:
        file_name = f"PPT{lesson['no']:02d}-{clean_filename(lesson['title'])}.pptx"
        output = output_dir / file_name
        write_lesson_pptx(
            template=template,
            output=output,
            lesson=lesson,
            lessons=lessons,
            course_title=course_title,
            teacher=args.teacher,
            school=args.school,
            motto=args.motto,
            slide_count=args.slide_count,
        )
        print(f"Generated {output}")

    manifest = {
        "template": str(template),
        "data_json": str(data_json),
        "output_dir": str(output_dir),
        "course_name": course_title,
        "teacher": args.teacher,
        "school": args.school,
        "slide_count_each": args.slide_count,
        "generation_method": "copy source PPTX package, keep original slide master/theme/layouts, trim to selected slide count, replace slide and notes text",
        "files": [p.name for p in sorted(output_dir.glob("*.pptx"))],
    }
    (output_dir / "build_manifest_actual_template.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    source_dir = output_dir / "_template_source"
    source_dir.mkdir(exist_ok=True)
    shutil.copy2(template, source_dir / clean_filename(args.template_copy_name))


if __name__ == "__main__":
    main()
