"""多 Agent 编排逻辑。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Dict, Optional

from dotenv import load_dotenv

from prompts import (
    PLANNER_SYSTEM,
    THESIS_SYSTEM,
    PPT_SYSTEM,
    DIAGRAM_SYSTEM,
    REVIEW_SYSTEM,
    build_project_brief,
)

load_dotenv()


@dataclass
class AgentOutputs:
    plan: str
    thesis: str
    ppt: str
    diagrams: str
    review: str
    mode: str


class LLMClient:
    """OpenAI Responses API 简单封装；未配置 Key 时自动进入本地模板模式。"""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = (api_key or os.getenv("OPENAI_API_KEY") or "").strip()
        self.model = (model or os.getenv("OPENAI_MODEL") or "gpt-4o-mini").strip()
        self._client = None

        if self.api_key:
            try:
                from openai import OpenAI

                self._client = OpenAI(api_key=self.api_key)
            except Exception:
                self._client = None

    @property
    def enabled(self) -> bool:
        return self._client is not None and bool(self.api_key)

    def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.35) -> str:
        """调用模型；若不可用，则返回本地模板内容。"""
        if not self.enabled:
            return mock_generate(system_prompt, user_prompt)

        try:
            response = self._client.responses.create(
                model=self.model,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
            )
            return response.output_text
        except TypeError:
            # 部分模型或 SDK 版本可能不支持 temperature 参数
            response = self._client.responses.create(
                model=self.model,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            return response.output_text
        except Exception as exc:
            return f"模型调用失败，已返回本地模板结果。\n\n错误信息：{exc}\n\n" + mock_generate(system_prompt, user_prompt)


def run_agent_workflow(project: Dict[str, str], code_context: str, api_key: str = "", model: str = "gpt-4o-mini") -> AgentOutputs:
    """按照 Planner -> Writer -> Diagram -> PPT -> Reviewer 的流程生成完整材料。"""
    client = LLMClient(api_key=api_key, model=model)
    brief = build_project_brief(project, code_context)

    plan_prompt = f"""
请为以下毕业设计项目制定完整生成计划，包括说明书章节结构、每章写作重点、答辩 PPT 页码安排、建议插入图表位置。\n\n{brief}
""".strip()
    plan = client.generate(PLANNER_SYSTEM, plan_prompt, temperature=0.25)

    thesis_prompt = f"""
请基于项目资料和规划内容，生成毕业设计说明书初稿。
要求至少包含：摘要、研究背景与意义、需求分析、系统设计、数据库设计、系统实现、系统测试、总结与展望。
如果用户指定了章节，则优先生成用户指定章节。\n\n【项目资料】\n{brief}\n\n【规划内容】\n{plan}
""".strip()
    thesis = client.generate(THESIS_SYSTEM, thesis_prompt, temperature=0.35)

    diagram_prompt = f"""
请基于以下项目资料与说明书内容，生成 Mermaid 图示代码。\n\n【项目资料】\n{brief}\n\n【说明书初稿摘要】\n{thesis[:6000]}
""".strip()
    diagrams = client.generate(DIAGRAM_SYSTEM, diagram_prompt, temperature=0.2)

    ppt_prompt = f"""
请根据以下毕业设计说明书初稿生成 10 分钟答辩 PPT 大纲与逐页讲稿。\n\n【项目资料】\n{brief}\n\n【说明书初稿】\n{thesis[:10000]}
""".strip()
    ppt = client.generate(PPT_SYSTEM, ppt_prompt, temperature=0.35)

    review_prompt = f"""
请审校下面的毕业设计材料，指出问题并给出修改建议。\n\n【说明书初稿】\n{thesis[:9000]}\n\n【PPT 讲稿】\n{ppt[:6000]}\n\n【图示代码】\n{diagrams[:4000]}
""".strip()
    review = client.generate(REVIEW_SYSTEM, review_prompt, temperature=0.25)

    return AgentOutputs(
        plan=plan,
        thesis=thesis,
        ppt=ppt,
        diagrams=diagrams,
        review=review,
        mode="AI 模型模式" if client.enabled else "本地模板模式",
    )


def mock_generate(system_prompt: str, user_prompt: str) -> str:
    """没有 API Key 时用于演示的本地模板生成。"""
    if "PPT" in system_prompt or "答辩" in system_prompt:
        return """
# 毕业答辩 PPT 大纲与逐页讲稿

## 第1页：封面
页面内容：项目名称、学生姓名、专业班级、指导教师、答辩日期。  
配图建议：使用学校主题色 #033E7C，底部加入简洁线条或系统相关图形。  
讲稿：各位老师好，我的毕业设计题目是本系统的设计与实现，下面我将从研究背景、需求分析、系统设计、功能实现、测试结果和总结展望几个方面进行汇报。

## 第2页：研究背景与意义
页面内容：传统管理方式存在信息分散、流程效率低、数据统计困难等问题。  
配图建议：左侧放问题图标，右侧放系统建设目标。  
讲稿：本课题围绕实际业务管理中的信息化需求展开，传统方式在数据维护、流程跟踪和统计分析方面存在不足，因此需要构建一个结构清晰、操作便捷的管理系统。

## 第3页：系统需求分析
页面内容：用户角色、核心功能、非功能需求。  
配图建议：插入用例图。  
讲稿：系统主要面向普通用户和管理员两类角色，普通用户完成业务操作，管理员负责基础数据、权限和系统维护。

## 第4页：系统总体架构
页面内容：前端展示层、后端业务层、数据持久层。  
配图建议：插入 B/S 三层架构图。  
讲稿：系统采用前后端分离架构，前端负责页面交互，后端负责业务处理，数据库负责数据存储。

## 第5页：数据库设计
页面内容：核心数据表和表间关系。  
配图建议：插入 ER 图。  
讲稿：数据库设计围绕用户、角色、业务主表和日志表展开，保证数据结构清晰，并支持后续查询统计。

## 第6页：核心功能实现
页面内容：登录认证、业务管理、数据查询、统计分析。  
配图建议：放功能模块截图或流程图。  
讲稿：系统功能实现时注重模块划分，每个模块对应独立的接口和页面，从而提高系统可维护性。

## 第7页：系统测试
页面内容：功能测试、兼容性测试、安全性测试、性能测试。  
配图建议：测试用例表。  
讲稿：测试阶段主要验证系统功能是否满足需求，同时检查页面兼容性、接口安全性以及高频操作下的响应情况。

## 第8页：总结与展望
页面内容：完成工作、不足之处、后续优化方向。  
讲稿：本系统基本完成了预期功能，后续可以从智能推荐、移动端适配和数据分析能力方面继续优化。
""".strip()

    if "图示" in system_prompt or "Mermaid" in system_prompt:
        return """
# Mermaid 图示代码

## 1. 系统架构图
```mermaid
flowchart TB
    A[用户浏览器] --> B[前端 Vue/HTML 页面]
    B --> C[后端接口服务]
    C --> D[业务逻辑层]
    D --> E[数据访问层]
    E --> F[(数据库)]
    C --> G[文件上传/日志管理]
```

## 2. 核心业务流程图
```mermaid
flowchart TD
    A[用户登录] --> B{身份校验}
    B -- 通过 --> C[进入系统首页]
    B -- 失败 --> D[提示错误信息]
    C --> E[选择业务功能]
    E --> F[提交业务数据]
    F --> G[后端校验与保存]
    G --> H[返回处理结果]
```

## 3. 用例图
```mermaid
flowchart LR
    User[普通用户] --> U1[登录系统]
    User --> U2[信息查询]
    User --> U3[业务申请]
    Admin[管理员] --> A1[用户管理]
    Admin --> A2[数据管理]
    Admin --> A3[统计分析]
    Admin --> A4[系统维护]
```

## 4. ER 图
```mermaid
erDiagram
    SYS_USER ||--o{ SYS_ROLE : has
    SYS_USER ||--o{ BUSINESS_RECORD : creates
    BUSINESS_RECORD ||--o{ BUSINESS_LOG : has
    SYS_USER {
        int id
        string username
        string password
        string role
    }
    BUSINESS_RECORD {
        int id
        string title
        string status
        datetime create_time
    }
```
""".strip()

    if "审校" in system_prompt:
        return """
# 审校建议

1. 说明书需要进一步补充系统角色与业务流程之间的对应关系，避免只描述功能而没有说明使用场景。
2. 系统设计章节建议插入总体架构图、功能模块图和核心流程图，使文字说明更加直观。
3. 数据库设计章节应补充核心表字段说明，并说明主键、外键及表间关系。
4. 系统测试章节建议增加测试用例表，至少覆盖登录、增删改查、权限控制和异常输入。
5. 答辩 PPT 应减少大段文字，每页保留 3—5 个关键词，详细内容放入讲稿中。
""".strip()

    if "规划" in user_prompt or "计划" in user_prompt:
        return """
# 毕业设计材料生成计划

## 一、说明书章节结构
建议按照“绪论—相关技术—需求分析—系统设计—系统实现—系统测试—总结与展望”的结构组织。绪论部分说明研究背景、研究意义和国内外研究现状；需求分析部分说明用户角色、功能性需求和非功能性需求；系统设计部分说明总体架构、功能模块、数据库设计和关键流程；实现部分结合前后端代码说明核心功能；测试部分给出测试环境、测试方法和测试用例。

## 二、建议插图位置
需求分析章节可插入系统用例图；系统设计章节可插入系统总体架构图、功能模块图和数据库 ER 图；系统实现章节可插入核心业务流程图；系统测试章节可插入测试用例表和测试结果表。

## 三、答辩 PPT 结构
答辩 PPT 建议控制在 10—12 页，包括封面、研究背景、需求分析、系统架构、数据库设计、功能实现、系统测试、创新点、总结与展望。
""".strip()

    return """
# 毕业设计说明书初稿

## 摘要
随着信息技术的发展，传统人工管理方式在数据维护、流程跟踪、统计分析和权限控制等方面逐渐暴露出效率低、数据分散和管理不规范等问题。为提升业务处理效率和系统化管理水平，本文设计并实现了一套面向实际业务场景的信息管理系统。系统采用前后端分离思想进行开发，前端负责页面展示与用户交互，后端负责业务逻辑处理和接口服务，数据库用于存储用户、角色、业务数据和操作记录。

## 第一章 绪论
本课题的研究背景来源于实际业务管理中对信息化、流程化和规范化的需求。传统方式往往依赖人工记录和线下流转，容易造成数据重复录入、查询效率低和统计结果不及时等问题。因此，构建一个功能完整、结构清晰、易于维护的信息管理系统具有较强的现实意义。

## 第二章 相关技术
系统可采用 B/S 架构进行设计，用户通过浏览器访问前端页面，后端通过接口提供数据服务。前端可采用 Vue、Element Plus 或 HTML/CSS/JavaScript 实现页面交互，后端可采用 Spring Boot、FastAPI 或 Flask 实现业务处理，数据库可选择 MySQL、PostgreSQL 或 SQLite 进行数据管理。

## 第三章 系统需求分析
系统功能需求主要包括用户登录、权限管理、基础数据维护、业务信息管理、条件查询、统计分析和日志记录等内容。非功能性需求包括易用性、安全性、可维护性、兼容性和响应性能等方面。系统需要保证用户能够快速完成常用操作，同时管理员能够对系统数据进行统一维护。

## 第四章 系统设计
系统总体上可划分为表示层、业务逻辑层和数据持久层。表示层负责页面展示和用户输入，业务逻辑层负责权限校验、业务规则处理和数据封装，数据持久层负责数据库访问和数据存储。该结构能够降低模块之间的耦合度，提高系统的可维护性和扩展性。

## 第五章 系统实现
系统实现过程中，可围绕登录认证、业务数据管理、条件查询、统计展示和权限控制等核心功能展开。登录模块负责用户身份校验，业务管理模块负责数据的增删改查，统计模块负责对关键数据进行汇总展示，权限模块负责区分不同角色的操作范围。

## 第六章 系统测试
系统测试主要包括功能测试、兼容性测试、安全性测试和性能测试。功能测试用于验证各模块是否符合需求；兼容性测试用于验证系统在不同浏览器和操作系统下的运行情况；安全性测试主要关注登录认证、权限控制和异常输入处理；性能测试用于观察系统在一定并发访问情况下的响应表现。

## 第七章 总结与展望
本文完成了系统的需求分析、总体设计、数据库设计、核心功能实现和系统测试。系统能够满足基本业务管理需求，但仍可在移动端适配、智能数据分析、可视化展示和权限细粒度控制等方面进一步完善。
""".strip()
