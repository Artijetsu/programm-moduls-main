from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from .auth import login_required
from .db import get_db

bp = Blueprint('blog', __name__)


def parse_tags(raw):
    result = []
    for value in (raw or '').split(','):
        tag = value.strip().lower().lstrip('#')[:40]
        if tag and tag not in result:
            result.append(tag)
    return result[:10]


def save_tags(db, post_id, names):
    db.execute('DELETE FROM post_tags WHERE post_id = ?', (post_id,))
    for name in names:
        db.execute('INSERT OR IGNORE INTO tags (name) VALUES (?)', (name,))
        tag_id = db.execute('SELECT id FROM tags WHERE name = ?', (name,)).fetchone()['id']
        db.execute('INSERT INTO post_tags (post_id, tag_id) VALUES (?, ?)', (post_id, tag_id))


def get_posts(tag=None, author_id=None):
    db = get_db()
    sql = """SELECT p.id, p.author_id, p.title, p.content, p.created_at,
                    u.email AS author_email,
                    (SELECT COUNT(*) FROM likes l WHERE l.post_id = p.id) AS like_count,
                    EXISTS(SELECT 1 FROM likes l WHERE l.post_id = p.id AND l.user_id = ?) AS liked
             FROM posts p JOIN users u ON u.id = p.author_id"""
    params = [g.user['id'] if g.user else -1]
    conditions = []
    if tag:
        conditions.append('EXISTS (SELECT 1 FROM post_tags pt JOIN tags t ON t.id = pt.tag_id WHERE pt.post_id = p.id AND t.name = ?)')
        params.append(tag)
    if author_id is not None:
        conditions.append('p.author_id = ?')
        params.append(author_id)
    if conditions:
        sql += ' WHERE ' + ' AND '.join(conditions)
    sql += ' ORDER BY p.created_at DESC, p.id DESC'
    posts = []
    for row in db.execute(sql, params).fetchall():
        post = dict(row)
        post['tags'] = [item['name'] for item in db.execute(
            'SELECT t.name FROM tags t JOIN post_tags pt ON pt.tag_id = t.id WHERE pt.post_id = ? ORDER BY t.name',
            (post['id'],)).fetchall()]
        posts.append(post)
    return posts


def get_post(post_id, check_author=False):
    post = get_db().execute('SELECT * FROM posts WHERE id = ?', (post_id,)).fetchone()
    if post is None:
        abort(404)
    if check_author and post['author_id'] != g.user['id']:
        abort(403)
    return post


@bp.route('/')
def index():
    tag = request.args.get('tag', '').strip().lower().lstrip('#')
    return render_template('blog/index.html', posts=get_posts(tag or None), selected_tag=tag)


@bp.route('/posts/new', methods=('GET', 'POST'))
@login_required
def create():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        if not title or not content:
            flash('Заполните название и текст публикации.', 'error')
        elif len(title) > 200:
            flash('Название не должно превышать 200 символов.', 'error')
        else:
            db = get_db()
            cursor = db.execute('INSERT INTO posts (author_id, title, content) VALUES (?, ?, ?)',
                                (g.user['id'], title, content))
            save_tags(db, cursor.lastrowid, parse_tags(request.form.get('tags')))
            db.commit()
            flash('Публикация добавлена.')
            return redirect(url_for('blog.index'))
    return render_template('blog/form.html', post=None, tags='')


@bp.route('/posts/<int:post_id>/edit', methods=('GET', 'POST'))
@login_required
def edit(post_id):
    post = get_post(post_id, check_author=True)
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        if not title or not content:
            flash('Заполните название и текст публикации.', 'error')
        elif len(title) > 200:
            flash('Название не должно превышать 200 символов.', 'error')
        else:
            db = get_db()
            db.execute('UPDATE posts SET title = ?, content = ? WHERE id = ?', (title, content, post_id))
            save_tags(db, post_id, parse_tags(request.form.get('tags')))
            db.commit()
            flash('Публикация обновлена.')
            return redirect(url_for('blog.index'))
    tags = ', '.join(item['name'] for item in get_db().execute(
        'SELECT t.name FROM tags t JOIN post_tags pt ON pt.tag_id = t.id WHERE pt.post_id = ? ORDER BY t.name',
        (post_id,)).fetchall())
    return render_template('blog/form.html', post=post, tags=tags)


@bp.post('/posts/<int:post_id>/delete')
@login_required
def delete(post_id):
    get_post(post_id, check_author=True)
    db = get_db()
    db.execute('DELETE FROM posts WHERE id = ?', (post_id,))
    db.commit()
    flash('Публикация удалена.')
    return redirect(url_for('blog.index'))


@bp.post('/posts/<int:post_id>/like')
@login_required
def toggle_like(post_id):
    get_post(post_id)
    db = get_db()
    exists = db.execute('SELECT 1 FROM likes WHERE post_id = ? AND user_id = ?',
                        (post_id, g.user['id'])).fetchone()
    if exists:
        db.execute('DELETE FROM likes WHERE post_id = ? AND user_id = ?', (post_id, g.user['id']))
    else:
        db.execute('INSERT INTO likes (post_id, user_id) VALUES (?, ?)', (post_id, g.user['id']))
    db.commit()
    return redirect(request.referrer if request.referrer and request.referrer.startswith(request.host_url)
                    else url_for('blog.index'))


@bp.route('/profile')
@login_required
def profile():
    return render_template('blog/profile.html', posts=get_posts(author_id=g.user['id']))


@bp.route('/users/<int:user_id>')
def user_profile(user_id):
    user = get_db().execute('SELECT id, email FROM users WHERE id = ?', (user_id,)).fetchone()
    if user is None:
        abort(404)
    return render_template('blog/user.html', profile=user, posts=get_posts(author_id=user_id))
