import tempfile
import unittest
from pathlib import Path
from flaskr import create_app
from flaskr.db import get_db, init_db


class BlogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app({'TESTING': True, 'SECRET_KEY': 'test',
                               'DATABASE': str(Path(self.temp.name) / 'test.sqlite')})
        self.client = self.app.test_client()
        with self.app.app_context():
            init_db()

    def tearDown(self):
        self.temp.cleanup()

    def register(self, email='one@example.com'):
        return self.client.post('/register', data={'reg_email': email, 'reg_pass': 'abcdef'},
                                follow_redirects=True)

    def test_auth_validation_and_duplicate(self):
        self.assertEqual(self.client.get('/').status_code, 200)
        self.assertEqual(self.client.get('/posts/new').status_code, 302)
        self.register()
        response = self.client.post('/register', data={'reg_email': 'one@example.com', 'reg_pass': 'abcdef'},
                                    follow_redirects=True)
        self.assertIn('уже зарегистрирован'.encode(), response.data)
        self.client.post('/logout')
        bad = self.client.post('/login', data={'log_name': 'one@example.com', 'log_pass': 'wrong'},
                               follow_redirects=True)
        self.assertIn('Неверная почта'.encode(), bad.data)
        good = self.client.post('/login', data={'log_name': 'one@example.com', 'log_pass': 'abcdef'},
                                follow_redirects=True)
        self.assertEqual(good.status_code, 200)

    def test_posts_tags_likes_permissions_and_delete(self):
        self.register()
        response = self.client.post('/posts/new', data={
            'title': 'First post', 'content': 'Hello!', 'tags': 'Flask, Python, flask'
        }, follow_redirects=True)
        self.assertIn(b'First post', response.data)
        with self.app.app_context():
            db = get_db()
            self.assertEqual(db.execute('SELECT COUNT(*) FROM posts').fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM post_tags').fetchone()[0], 2)
        self.assertIn(b'First post', self.client.get('/?tag=flask').data)
        self.assertNotIn(b'First post', self.client.get('/?tag=missing').data)
        self.client.post('/posts/1/like')
        with self.app.app_context():
            self.assertEqual(get_db().execute('SELECT COUNT(*) FROM likes').fetchone()[0], 1)
        self.client.post('/posts/1/like')
        with self.app.app_context():
            self.assertEqual(get_db().execute('SELECT COUNT(*) FROM likes').fetchone()[0], 0)
        self.client.post('/logout')
        self.register('two@example.com')
        self.assertEqual(self.client.post('/posts/1/delete').status_code, 403)
        self.assertEqual(self.client.post('/posts/1/edit', data={'title': 'x', 'content': 'y'}).status_code, 403)
        self.client.post('/logout')
        self.client.post('/login', data={'log_name': 'one@example.com', 'log_pass': 'abcdef'})
        edited = self.client.post('/posts/1/edit', data={
            'title': 'Edited', 'content': 'Updated', 'tags': 'newtag'
        }, follow_redirects=True)
        self.assertIn(b'Edited', edited.data)
        self.assertIn(b'Edited', self.client.get('/?tag=newtag').data)
        self.client.post('/posts/1/delete')
        with self.app.app_context():
            db = get_db()
            self.assertEqual(db.execute('SELECT COUNT(*) FROM posts').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM likes').fetchone()[0], 0)

    def test_profile_and_author_page(self):
        self.register()
        self.client.post('/posts/new', data={'title': 'Profile post', 'content': 'Body'})
        self.assertEqual(self.client.get('/profile').status_code, 200)
        self.assertEqual(self.client.get('/users/1').status_code, 200)
        self.assertEqual(self.client.get('/users/999').status_code, 404)


if __name__ == '__main__':
    unittest.main()
