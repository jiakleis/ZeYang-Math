from pptx import Presentation
from pptx.util import Inches, Pt, Cm
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
import os

prs = Presentation()

BLUE_PRIMARY = RGBColor(26, 72, 118)
BLUE_SECONDARY = RGBColor(54, 128, 191)
BLUE_LIGHT = RGBColor(221, 240, 255)
WHITE = RGBColor(255, 255, 255)
GRAY = RGBColor(100, 100, 100)
GREEN = RGBColor(0, 150, 100)
ORANGE = RGBColor(255, 183, 77)

screenshots_dir = "e:\\泽洋初中数学学习系统 - 副本\\澤洋數學軟件圖片\\"

def add_full_slide():
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = WHITE
    return slide

def add_header(slide, title_text):
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), prs.slide_width - Inches(1), Inches(0.7))
    tf = title_box.text_frame
    tf.text = title_text
    tf.paragraphs[0].font.color.rgb = BLUE_PRIMARY
    tf.paragraphs[0].font.size = Pt(32)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER

def add_title_slide():
    slide = add_full_slide()
    
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = BLUE_PRIMARY
    
    img_path = os.path.join(screenshots_dir, "1.png")
    if os.path.exists(img_path):
        slide.shapes.add_picture(img_path, Inches(0.5), Inches(0.5), width=prs.slide_width - Inches(1), height=Inches(5))
    
    title_box = slide.shapes.add_textbox(Inches(0), Inches(5.5), prs.slide_width, Inches(1.5))
    title_box.fill.solid()
    title_box.fill.fore_color.rgb = BLUE_PRIMARY
    title_box.line.fill.background()
    
    tf = title_box.text_frame
    tf.text = "泽洋初中数学学习系统"
    tf.paragraphs[0].font.color.rgb = WHITE
    tf.paragraphs[0].font.size = Pt(40)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    
    p = tf.add_paragraph()
    p.text = "AI辅助个性化数学学习平台"
    p.font.color.rgb = BLUE_LIGHT
    p.font.size = Pt(20)
    p.alignment = PP_ALIGN.CENTER

def add_slide_with_image(img_name, title, desc_lines):
    slide = add_full_slide()
    
    add_header(slide, title)
    
    img_path = os.path.join(screenshots_dir, img_name)
    if os.path.exists(img_path):
        slide.shapes.add_picture(img_path, Inches(0.5), Inches(1.2), width=prs.slide_width - Inches(1), height=Inches(4.8))
    
    desc_box = slide.shapes.add_textbox(Inches(0), Inches(6), prs.slide_width, Inches(1.5))
    desc_box.fill.solid()
    desc_box.fill.fore_color.rgb = BLUE_LIGHT
    desc_box.line.fill.background()
    
    tf = desc_box.text_frame
    for i, line in enumerate(desc_lines):
        if i == 0:
            tf.text = line
            tf.paragraphs[0].font.color.rgb = BLUE_PRIMARY
            tf.paragraphs[0].font.size = Pt(18)
            tf.paragraphs[0].font.bold = True
            tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        else:
            p = tf.add_paragraph()
            p.text = line
            p.font.color.rgb = GRAY
            p.font.size = Pt(16)
            p.alignment = PP_ALIGN.CENTER

def add_slide_2():
    desc = [
        "项目背景：传统数学学习痛点",
        "• 不知道自己的薄弱知识点",
        "• 错题难以持续复习",
        "• 练习缺少针对性",
    ]
    add_slide_with_image("2.png", "项目背景", desc)

def add_slide_3():
    desc = [
        "产品设计理念：完整学习闭环",
        "知识点管理 → 智能练习 → 答题 → 自动评分 → 错题管理 → 学习分析",
        "形成从学习到反馈的完整闭环，让学习更高效",
    ]
    add_slide_with_image("3.png", "产品设计理念", desc)

def add_slide_4():
    desc = [
        "学生端功能：智能练习",
        "• 按年级/知识点/难度自定义练习",
        "• 题量可选1-20题",
        "• 支持选择题和解答题",
    ]
    add_slide_with_image("4.png", "智能练习", desc)

def add_slide_5():
    desc = [
        "学生端功能：答题与评分",
        "• 选择题点击作答，解答题输入答案",
        "• 提交后即时自动评分",
        "• 显示每题正确答案和解析",
    ]
    add_slide_with_image("5.png", "答题评分", desc)

def add_slide_6():
    desc = [
        "学生端功能：错题本",
        "• 错题自动收录，按知识点分类",
        "• 显示原题、你的答案、标准答案",
        "• 支持反复复习，巩固薄弱环节",
    ]
    add_slide_with_image("6.png", "错题管理", desc)

def add_slide_7():
    desc = [
        "学生端功能：学习数据分析",
        "• 知识点掌握度可视化展示",
        "• 正确率趋势和学习时长统计",
        "• 今日/本周/总计多维度数据",
    ]
    add_slide_with_image("7.png", "学习数据分析", desc)

def add_slide_8():
    desc = [
        "AI智能题库：管理员功能",
        "• Provider选择（Fake/DeepSeek）",
        "• AI生成题目，人工审核",
        "• 审核通过后发布到题库供学生使用",
    ]
    add_slide_with_image("8.png", "AI智能题库", desc)

def add_slide_9():
    desc = [
        "项目成果与未来展望",
        "已完成：Windows桌面软件、学习闭环、AI真实调用、题库流程",
        "未来：更多年级内容、中考专题训练、个性化推荐、AI学习助手",
    ]
    add_slide_with_image("9.png", "项目成果与展望", desc)

add_title_slide()
add_slide_2()
add_slide_3()
add_slide_4()
add_slide_5()
add_slide_6()
add_slide_7()
add_slide_8()
add_slide_9()

output_path = "e:\\泽洋初中数学学习系统 - 副本\\docs\\Zeyang_Math_System_Intro_Final_new.pptx"
prs.save(output_path)

print(f"PPT saved to: {output_path}")
print(f"File size: {os.path.getsize(output_path) / 1024 / 1024:.2f} MB")
print(f"Number of slides: {len(prs.slides)}")