"""毕业设计说明书与答辩材料生成 Agent
运行：streamlit run app.py
"""

from __future__ import annotations

import os
import streamlit as st

from agents import run_agent_workflow
from exporters import markdown_to_docx_bytes, markdown_to_pptx_bytes, markdown_to_txt_bytes
from utils import extract_uploaded_files_context, join_outputs, rough_token_estimate

st.set_page_config(
    page_title="毕设说明书与答辩材料生成 Agent",
    page_icon="🎓",
    layout="wide",
)

THEME = "#033E7C"

st.markdown(
    f"""
<style>
.block-container {{padding-top: 1.5rem;}}
.main-title {{font-size: 30px; font-weight: 800; color: {THEME}; margin-bottom: 0.2rem;}}
.sub-title {{color: #666; margin-bottom: 1.2rem;}}
.agent-card {{border: 1px solid #E6EAF0; border-radius: 14px; padding: 14px; background: #FAFBFD;}}
.small-tip {{font-size: 13px; color: #777;}}
</style>
""",
    unsafe_allow_html=True,
)

st.markdown('<div class="main-title">🎓 毕设说明书与答辩材料生成 Agent</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">输入项目资料，可自动生成说明书初稿、答辩 PPT 大纲、逐页讲稿、Mermaid 图示和审校建议。</div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("模型设置")
    api_key_input = st.text_input("OPENAI_API_KEY（可选）", type="password", help="也可以在 .env 中配置 OPENAI_API_KEY")
    default_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    model = st.text_input("模型名称", value=default_model)
    st.caption("未填写 API Key 时，系统会进入本地模板模式，可用于演示界面和导出功能。")

    st.divider()
    st.header("生成范围")
    generate_all = st.checkbox("一键生成全部材料", value=True)
    st.markdown("""
    <div class="small-tip">
    Agent 流程：规划 Agent → 说明书写作 Agent → 图示 Agent → PPT Agent → 审校 Agent
    </div>
    """, unsafe_allow_html=True)

col1, col2 = st.columns([0.95, 1.05])

with col1:
    st.subheader("1. 项目信息")
    title = st.text_input("项目名称", value="基于 Spring Boot 的科研团队内部管理系统的设计与实现")
    major = st.text_input("专业/方向", value="软件工程")
    project_type = st.selectbox(
        "项目类型",
        ["Web 管理系统", "深度学习/目标检测系统", "大数据分析系统", "移动端应用", "其他"],
        index=0,
    )
    tech_stack = st.text_area(
        "技术栈",
        value="后端：Java 17、Spring Boot、MyBatis-Plus、Spring Security/JWT；前端：Vue 3、Element Plus、ECharts；数据库：MySQL 8.0；测试工具：Postman、JMeter。",
        height=90,
    )
    modules = st.text_area(
        "核心功能模块",
        value="用户登录与权限管理、团队成员管理、科研项目管理、任务分配、成果管理、通知公告、数据统计、系统日志。",
        height=110,
    )
    roles = st.text_input("系统角色", value="普通成员、项目负责人、管理员")

with col2:
    st.subheader("2. 数据库与格式要求")
    database = st.text_area(
        "数据库/数据表",
        value="sys_user、sys_role、sys_permission、project、task、achievement、notice、operation_log。",
        height=90,
    )
    format_requirements = st.text_area(
        "学校/格式要求",
        value="说明书按绪论、相关技术、需求分析、系统设计、系统实现、系统测试、总结与展望组织；文字正式，适合毕业设计说明书。答辩时间 10 分钟左右。",
        height=110,
    )
    target_sections = st.text_area(
        "希望生成的章节",
        value="完整说明书初稿、答辩 PPT 大纲、逐页讲稿、系统架构图、用例图、流程图、ER图、测试用例表。",
        height=90,
    )
    uploaded_files = st.file_uploader(
        "上传代码 zip 或关键文件（可选）",
        type=["zip", "py", "java", "vue", "js", "ts", "sql", "md", "txt", "yml", "yaml", "xml", "json", "html", "css"],
        accept_multiple_files=True,
    )

project = {
    "title": title,
    "major": major,
    "project_type": project_type,
    "tech_stack": tech_stack,
    "modules": modules,
    "roles": roles,
    "database": database,
    "format_requirements": format_requirements,
    "target_sections": target_sections,
}

st.divider()

left, right = st.columns([1, 1])
with left:
    run_btn = st.button("🚀 开始生成", type="primary", use_container_width=True)
with right:
    clear_btn = st.button("清空生成结果", use_container_width=True)

if clear_btn:
    for key in ["outputs", "all_markdown", "code_context"]:
        st.session_state.pop(key, None)
    st.success("已清空。")

if run_btn:
    with st.status("Agent 正在处理项目资料……", expanded=True) as status:
        st.write("读取上传文件与代码摘要……")
        code_context = extract_uploaded_files_context(uploaded_files) if uploaded_files else ""
        st.session_state["code_context"] = code_context
        st.write(f"代码上下文粗略 token：约 {rough_token_estimate(code_context)}")

        st.write("执行多 Agent 生成流程……")
        outputs = run_agent_workflow(project, code_context, api_key=api_key_input, model=model)
        st.session_state["outputs"] = outputs

        all_markdown = join_outputs(
            生成计划=outputs.plan,
            毕业设计说明书初稿=outputs.thesis,
            答辩PPT大纲与逐页讲稿=outputs.ppt,
            Mermaid图示代码=outputs.diagrams,
            审校建议=outputs.review,
        )
        st.session_state["all_markdown"] = all_markdown
        st.write(f"运行模式：{outputs.mode}")
        st.write(f"生成内容粗略 token：约 {rough_token_estimate(all_markdown)}")
        status.update(label="生成完成", state="complete")

if "outputs" in st.session_state:
    outputs = st.session_state["outputs"]
    all_markdown = st.session_state["all_markdown"]

    st.success(f"生成完成｜当前模式：{outputs.mode}")

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "生成计划", "说明书初稿", "答辩 PPT", "Mermaid 图示", "审校建议", "导出"
    ])

    with tab1:
        st.markdown(outputs.plan)
    with tab2:
        st.markdown(outputs.thesis)
    with tab3:
        st.markdown(outputs.ppt)
    with tab4:
        st.markdown(outputs.diagrams)
        st.info("复制 Mermaid 代码到 Mermaid Live Editor、Typora、Obsidian 或部分 Markdown 编辑器即可渲染图形。")
    with tab5:
        st.markdown(outputs.review)
    with tab6:
        st.subheader("导出文件")
        safe_title = "毕业设计材料"
        txt_bytes = markdown_to_txt_bytes(all_markdown)
        docx_bytes = markdown_to_docx_bytes(all_markdown, title=safe_title)
        pptx_bytes = markdown_to_pptx_bytes(outputs.ppt, project_title=title, theme_color="033E7C")

        d1, d2, d3 = st.columns(3)
        with d1:
            st.download_button(
                "下载 Markdown/TXT",
                data=txt_bytes,
                file_name="毕业设计材料.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with d2:
            st.download_button(
                "下载 Word 初稿",
                data=docx_bytes,
                file_name="毕业设计说明书初稿.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        with d3:
            st.download_button(
                "下载 PPTX 初稿",
                data=pptx_bytes,
                file_name="毕业答辩PPT初稿.pptx",
                mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                use_container_width=True,
            )
else:
    st.info("填写项目信息后，点击“开始生成”。建议先不上传代码测试流程，再上传项目 zip 生成更贴合代码结构的材料。")

with st.expander("使用说明"):
    st.markdown(
        """
1. 安装依赖：`pip install -r requirements.txt`  
2. 配置 API Key：复制 `.env.example` 为 `.env`，填写 `OPENAI_API_KEY`，或在左侧输入框填写。  
3. 启动项目：`streamlit run app.py`  
4. 上传项目代码时，建议上传 zip，系统会自动忽略 node_modules、target、dist、.git 等目录。  
5. 生成结果可导出为 Markdown、Word 和 PPTX 初稿，后续仍需人工检查和排版。  
        """.strip()
    )
