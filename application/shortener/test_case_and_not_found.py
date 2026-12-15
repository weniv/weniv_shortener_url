"""2026-12-15: weniv.link/2026aid30final 을 크롬으로 열면 처음 화면만 나온 문제.

대문자로 친 주소(2026AID30FINAL)와 글자가 빠진 주소(2026aidfinal)가 없는 코드로 처리돼 처음 화면으로 302 됐고,
크롬 주소창이 그 주소를 기억해 맞게 쳐도 같은 곳으로 갔다.
"""

from django.core.cache import cache
from django.test import TestCase

from .models import ShortenURL


class CaseInsensitiveAndNotFoundTest(TestCase):
    def setUp(self):
        cache.clear()
        ShortenURL.objects.create(original_url='https://forms.gle/final', shorten_url='https://weniv.link/2026aid30final')

    def test_exact_code_still_redirects(self):
        response = self.client.get('/2026aid30final/')
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], 'https://forms.gle/final')

    def test_code_with_other_case_redirects_to_same_link(self):
        for path in ('/2026AID30FINAL/', '/2026Aid30Final/'):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302, path)
            self.assertEqual(response['Location'], 'https://forms.gle/final', path)

    def test_other_case_is_cached_under_saved_key_only(self):
        self.client.get('/2026AID30FINAL/')
        self.assertEqual(cache.get('https://weniv.link/2026aid30final'), 'https://forms.gle/final')
        self.assertIsNone(cache.get('https://weniv.link/2026AID30FINAL'))

    def test_exact_match_wins_and_ambiguous_case_is_not_guessed(self):
        ShortenURL.objects.create(original_url='https://example.com/upper', shorten_url='https://weniv.link/AbCdEf')
        ShortenURL.objects.create(original_url='https://example.com/lower', shorten_url='https://weniv.link/abcdef')
        self.assertEqual(self.client.get('/AbCdEf/')['Location'], 'https://example.com/upper')
        self.assertEqual(self.client.get('/abcdef/')['Location'], 'https://example.com/lower')
        self.assertEqual(self.client.get('/ABCDEF/').status_code, 404)

    def test_unknown_code_shows_not_found_page_instead_of_home(self):
        response = self.client.get('/2026aidfinal/')
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response['Cache-Control'], 'no-store')
        self.assertContains(response, 'weniv.link/2026aidfinal', status_code=404)
        self.assertContains(response, '없는 단축 주소', status_code=404)

    def test_not_found_page_escapes_code(self):
        response = self.client.get('/%3Cscript%3Ex/')
        self.assertEqual(response.status_code, 404)
        self.assertNotContains(response, '<script>x', status_code=404)
