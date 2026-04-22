# 导入必需的库
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from datetime import datetime

# 1. 初始化Flask应用
app = Flask(__name__)
app.secret_key = "mini_exam_system_2026_secret_key"
DB_NAME = "exam.db"

# ==============================================
# 数据库工具函数：连接数据库
# ==============================================
def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

# ==============================================
# 初始化数据库：创建所有表
# ==============================================
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # 用户表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
        )
    ''')

    # 题目表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            answer TEXT NOT NULL,
            creator TEXT NOT NULL
        )
    ''')

    # 答题记录表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            user_answer TEXT NOT NULL,
            score INTEGER NOT NULL,
            create_time TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (question_id) REFERENCES questions (id)
        )
    ''')

    conn.commit()
    conn.close()
    print("✅ 数据库初始化完成！")

# ==============================================
# 首页
# ==============================================
@app.route('/')
def index():
    if 'username' in session:
        return render_template('index.html', username=session['username'], role=session['role'])
    return redirect(url_for('login'))

# ==============================================
# 用户注册
# ==============================================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
            existing_user = cursor.fetchone()

            if existing_user:
                flash("❌ 用户名已存在！")
                return redirect(url_for('register'))

            cursor.execute(
                'INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                (username, password, role)
            )
            conn.commit()
            conn.close()
            flash("✅ 注册成功！请登录")
            return redirect(url_for('login'))

        except Exception as e:
            flash(f"❌ 注册失败：{str(e)}")
            return redirect(url_for('register'))

    return render_template('register.html')

# ==============================================
# 用户登录
# ==============================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            session['username'] = user['username']
            session['user_id'] = user['id']
            session['role'] = user['role']
            flash("✅ 登录成功！")
            return redirect(url_for('index'))
        else:
            flash("❌ 用户名或密码错误！")
            return redirect(url_for('login'))

    return render_template('login.html')

# ==============================================
# 退出登录
# ==============================================
@app.route('/logout')
def logout():
    session.clear()
    flash("✅ 已退出登录")
    return redirect(url_for('login'))

# ==============================================
# 【管理员】添加题目页面
# ==============================================
@app.route('/add_question', methods=['GET', 'POST'])
def add_question():
    # 权限校验：只有管理员能出题
    if 'role' not in session or session['role'] != 'admin':
        flash("❌ 权限不足，仅管理员可添加题目！")
        return redirect(url_for('index'))

    if request.method == 'POST':
        content = request.form['content']
        option_a = request.form['option_a']
        option_b = request.form['option_b']
        option_c = request.form['option_c']
        option_d = request.form['option_d']
        answer = request.form['answer'].strip().upper()  # 转大写，避免大小写问题
        creator = session['username']

        # 简单校验
        if answer not in ['A', 'B', 'C', 'D']:
            flash("❌ 正确答案只能是 A/B/C/D！")
            return redirect(url_for('add_question'))

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO questions (content, option_a, option_b, option_c, option_d, answer, creator)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (content, option_a, option_b, option_c, option_d, answer, creator))
            conn.commit()
            conn.close()
            flash("✅ 题目添加成功！")
            return redirect(url_for('add_question'))
        except Exception as e:
            flash(f"❌ 添加失败：{str(e)}")
            return redirect(url_for('add_question'))

    # GET请求：显示出题页面 + 已添加题目列表
    conn = get_db_connection()
    questions = conn.execute('SELECT * FROM questions').fetchall()
    conn.close()
    return render_template('add_question.html', questions=questions)

# ==============================================
# 【管理员】修改题目
# ==============================================
@app.route('/edit_question/<int:qid>', methods=['GET', 'POST'])
def edit_question(qid):
    # 权限校验
    if 'role' not in session or session['role'] != 'admin':
        flash("❌ 权限不足，仅管理员可修改题目！")
        return redirect(url_for('index'))

    conn = get_db_connection()
    # 获取当前要修改的题目
    question = conn.execute('SELECT * FROM questions WHERE id = ?', (qid,)).fetchone()
    if not question:
        conn.close()
        flash("❌ 题目不存在！")
        return redirect(url_for('add_question'))

    if request.method == 'POST':
        # 接收修改后的内容
        content = request.form['content']
        option_a = request.form['option_a']
        option_b = request.form['option_b']
        option_c = request.form['option_c']
        option_d = request.form['option_d']
        answer = request.form['answer'].strip().upper()

        # 校验答案
        if answer not in ['A', 'B', 'C', 'D']:
            flash("❌ 正确答案只能是 A/B/C/D！")
            conn.close()
            return redirect(url_for('edit_question', qid=qid))

        try:
            # 更新题目
            conn.execute('''
                UPDATE questions 
                SET content=?, option_a=?, option_b=?, option_c=?, option_d=?, answer=?
                WHERE id=?
            ''', (content, option_a, option_b, option_c, option_d, answer, qid))
            conn.commit()
            flash("✅ 题目修改成功！")
        except Exception as e:
            flash(f"❌ 修改失败：{str(e)}")
        finally:
            conn.close()
        return redirect(url_for('add_question'))

    # GET请求：显示修改页面，回显原有题目信息
    conn.close()
    return render_template('edit_question.html', question=question)

# ==============================================
# 【管理员】删除题目
# ==============================================
@app.route('/delete_question/<int:qid>')
def delete_question(qid):
    # 权限校验
    if 'role' not in session or session['role'] != 'admin':
        flash("❌ 权限不足，仅管理员可删除题目！")
        return redirect(url_for('index'))

    try:
        conn = get_db_connection()
        # 先检查该题目是否有答题记录（可选：避免删除有历史记录的题目）
        answers = conn.execute('SELECT * FROM answers WHERE question_id = ?', (qid,)).fetchone()
        if answers:
            flash("⚠️ 该题目已有答题记录，不建议删除！")
            conn.close()
            return redirect(url_for('add_question'))

        # 删除题目
        conn.execute('DELETE FROM questions WHERE id = ?', (qid,))
        conn.commit()
        conn.close()
        flash("✅ 题目删除成功！")
    except Exception as e:
        flash(f"❌ 删除失败：{str(e)}")
    return redirect(url_for('add_question'))

# ==============================================
# 【用户】考试答题页面
# ==============================================
@app.route('/exam')
def exam():
    if 'username' not in session:
        flash("❌ 请先登录！")
        return redirect(url_for('login'))

    # 取出所有题目
    conn = get_db_connection()
    questions = conn.execute('SELECT * FROM questions').fetchall()
    conn.close()

    if not questions:
        flash("⚠️ 暂无考试题目，请联系管理员添加！")
        return redirect(url_for('index'))

    return render_template('exam.html', questions=questions)

# ==============================================
# 【提交答案 + 自动判分】
# ==============================================
@app.route('/submit', methods=['POST'])
def submit():
    if 'user_id' not in session:
        flash("❌ 登录已过期，请重新登录！")
        return redirect(url_for('login'))

    user_id = session['user_id']
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 获取所有题目ID
    conn = get_db_connection()
    questions = conn.execute('SELECT * FROM questions').fetchall()

    total = len(questions)
    correct = 0
    result_list = []

    # 遍历每一题，对比答案
    for q in questions:
        qid = q['id']
        correct_ans = q['answer']
        # 获取用户本题选择的答案
        user_ans = request.form.get(f'q_{qid}', '').strip().upper()

        # 判分
        score = 100 / total if user_ans == correct_ans else 0
        if score > 0:
            correct += 1

        # 存入答题记录
        conn.execute('''
            INSERT INTO answers (user_id, question_id, user_answer, score, create_time)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, qid, user_ans, int(score), now))

        # 保存结果用于展示
        result_list.append({
            'content': q['content'],
            'user_ans': user_ans,
            'correct_ans': correct_ans,
            'is_correct': user_ans == correct_ans
        })

    conn.commit()
    conn.close()

    # 最终得分
    final_score = round(100 * correct / total) if total > 0 else 0

    return render_template('result.html',
                           score=final_score,
                           correct=correct,
                           total=total,
                           result_list=result_list)

# ==============================================
# 【管理员】成绩统计页面（所有用户）
# ==============================================
@app.route('/admin_stat')
def admin_stat():
    # 权限校验
    if 'role' not in session or session['role'] != 'admin':
        flash("❌ 权限不足，仅管理员可查看统计！")
        return redirect(url_for('index'))

    conn = get_db_connection()
    # 统计每个用户的总分、答题次数、正确率
    # 关联users和answers表，按用户分组
    user_stats = conn.execute('''
        SELECT 
            u.id AS user_id,
            u.username,
            COUNT(a.id) AS exam_count,  -- 答题次数（每提交一次算一次）
            SUM(a.score) AS total_score, -- 总分（所有答题记录得分总和）
            ROUND(AVG(a.score) * 100 / (100.0 / (SELECT COUNT(*) FROM questions)), 2) AS correct_rate
            -- 正确率：平均每题得分 / 每题满分（100/总题数） * 100%
        FROM users u
        LEFT JOIN answers a ON u.id = a.user_id
        WHERE u.role = 'user'  -- 只统计普通用户
        GROUP BY u.id, u.username
        ORDER BY total_score DESC
    ''').fetchall()

    # 统计所有题目正确率
    question_stats = conn.execute('''
        SELECT 
            q.id AS qid,
            q.content,
            COUNT(a.id) AS answer_count,  -- 该题被答题次数
            SUM(CASE WHEN a.user_answer = q.answer THEN 1 ELSE 0 END) AS correct_count,  -- 答对次数
            ROUND(
                (SUM(CASE WHEN a.user_answer = q.answer THEN 1 ELSE 0 END) * 1.0 / 
                CASE WHEN COUNT(a.id) = 0 THEN 1 ELSE COUNT(a.id) END) * 100, 2
            ) AS correct_rate  -- 题目正确率
        FROM questions q
        LEFT JOIN answers a ON q.id = a.question_id
        GROUP BY q.id, q.content
        ORDER BY correct_rate ASC
    ''').fetchall()

    conn.close()
    return render_template('admin_stat.html', user_stats=user_stats, question_stats=question_stats)

# ==============================================
# 【管理员】查看单用户答题详情
# ==============================================
@app.route('/user_detail/<int:user_id>')
def user_detail(user_id):
    # 权限校验
    if 'role' not in session or session['role'] != 'admin':
        flash("❌ 权限不足，仅管理员可查看！")
        return redirect(url_for('index'))

    conn = get_db_connection()
    # 获取用户信息
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    if not user or user['role'] != 'user':
        conn.close()
        flash("❌ 普通用户不存在！")
        return redirect(url_for('admin_stat'))

    # 获取该用户所有答题记录（按时间倒序）
    answers = conn.execute('''
        SELECT 
            a.id AS answer_id,
            a.create_time,
            a.user_answer,
            a.score,
            q.content,
            q.answer AS correct_answer
        FROM answers a
        JOIN questions q ON a.question_id = q.id
        WHERE a.user_id = ?
        ORDER BY a.create_time DESC
    ''', (user_id,)).fetchall()

    # 计算该用户的总分、平均得分
    total_score = sum([ans['score'] for ans in answers])
    avg_score = round(total_score / len(answers), 2) if answers else 0

    conn.close()
    return render_template('user_detail.html', user=user, answers=answers, total_score=total_score, avg_score=avg_score)

# ==============================================
# 【普通用户】查看个人历史答题记录
# ==============================================
@app.route('/user_history')
def user_history():
    if 'user_id' not in session:
        flash("❌ 请先登录！")
        return redirect(url_for('login'))

    user_id = session['user_id']
    conn = get_db_connection()

    # 获取当前用户所有答题记录（按时间倒序，分组显示每次考试）
    # 思路：按答题时间分组（同一时间提交的为一次考试）
    history = conn.execute('''
        SELECT 
            a.create_time,
            SUM(a.score) AS exam_score,  -- 单次考试总分
            COUNT(a.id) AS question_count,  -- 单次考试题目数
            SUM(CASE WHEN a.user_answer = q.answer THEN 1 ELSE 0 END) AS correct_count  -- 单次答对题数
        FROM answers a
        JOIN questions q ON a.question_id = q.id
        WHERE a.user_id = ?
        GROUP BY a.create_time
        ORDER BY a.create_time DESC
    ''', (user_id,)).fetchall()

    conn.close()
    return render_template('user_history.html', history=history)

# ==============================================
# 【普通用户】查看单次考试详情
# ==============================================
@app.route('/history_detail/<string:time>')
def history_detail(time):
    if 'user_id' not in session:
        flash("❌ 请先登录！")
        return redirect(url_for('login'))

    user_id = session['user_id']
    conn = get_db_connection()

    # 获取该时间点的所有答题记录
    details = conn.execute('''
        SELECT 
            q.content,
            q.option_a,
            q.option_b,
            q.option_c,
            q.option_d,
            q.answer AS correct_answer,
            a.user_answer,
            a.score
        FROM answers a
        JOIN questions q ON a.question_id = q.id
        WHERE a.user_id = ? AND a.create_time = ?
    ''', (user_id, time)).fetchall()

    if not details:
        conn.close()
        flash("❌ 该次考试记录不存在！")
        return redirect(url_for('user_history'))

    # 计算该次考试得分、正确率
    total_score = sum([d['score'] for d in details])
    correct_count = sum([1 for d in details if d['user_answer'] == d['correct_answer']])
    total_question = len(details)
    correct_rate = round((correct_count / total_question) * 100, 2) if total_question else 0

    conn.close()
    return render_template('history_detail.html', details=details, time=time,
                           total_score=total_score, correct_count=correct_count,
                           total_question=total_question, correct_rate=correct_rate)

# ==============================================
# 程序入口
# ==============================================
if __name__ == '__main__':
    init_db()
    app.run(debug=True)