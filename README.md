# 考试系统 MiniExamSystem
版本：v1.0
开发语言：Python + Flask
协作分支：bridge
修改说明：更新项目使用说明，添加协作流程说明

学生02：nfpz
密码：123123

| 模块分类 | 核心功能 | 对应代码逻辑 (Route/Function) | 涉及数据表 |
| :--- | :--- | :--- | :--- |
| 用户管理 | 注册、登录、登出 | `/register`, `/login`, `/logout` | `users` |
| 题库管理 | 增删改查题目 | `/add_question`, `/edit_question` | `questions` |
| 考试核心 | 答题、自动判卷 | `/exam`, `/submit` (计算得分逻辑) | `questions`, `answers` |
| 个人中心 | 查看历史记录 | `/user_history`, `/history_detail` | `answers` |
| 管理统计 | 全局统计、用户详情 | `/admin_stat`, `/user_detail` | `users`, `answers` |

A. 数据库模型 (Model)
系统通过 init_db() 函数初始化了三张核心表，构成了数据基石：
用户表 (users): 存储账号、密码和角色（区分管理员 admin 和普通用户 user）。
题目表 (questions): 存储题干、四个选项和正确答案。
答题记录表 (answers): 记录每一次用户的作答详情、得分和时间，是统计功能的数据来源。
B. 权限控制系统
代码中通过 session 实现了严格的角色隔离：
管理员 (Admin): 可以添加、修改、删除题目，并查看所有人的成绩统计和详细记录。
普通用户 (User): 仅能参加考试、查看自己的历史成绩和答题详情。
C. 业务逻辑层 (Controller/Route)
所有的 @app.route 装饰器定义了具体的业务接口，逻辑非常清晰：
基础服务: 登录、注册、登出。
核心考试: 抽取题目 -> 用户作答 -> 提交判分 -> 记录结果。
统计分析: 自动计算正确率、平均分和排行榜。
D. 页面展示层 (View)
所有的 render_template 调用对应的 HTML 文件（如 exam.html, result.html），负责将数据呈现给用户。
