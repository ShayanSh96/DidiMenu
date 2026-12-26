from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .admin import MenuHeaderVideoForm
from .models import Category, MenuHeaderVideo


class MenuHeaderVideoTests(TestCase):
    def setUp(self):
        self.header, _ = MenuHeaderVideo.objects.get_or_create(pk=1)
        self.category = Category.objects.create(name="Test category", slug="test-category")
        self.url = reverse("menu:home")

    def test_default_header_without_video(self):
        self.assertNotContains(self.client.get(self.url), 'class="menu-header-video"')

    def test_active_video_on_menu_and_selected_category(self):
        self.header.video = "menu/header_videos/test.mp4"
        self.header.is_active = True
        self.header.save()
        for query in ("?lang=fa", "?lang=en", "?category=test-category&lang=ar"):
            response = self.client.get(self.url + query)
            self.assertContains(response, 'class="menu-header-video"')
            self.assertContains(response, "/menu/header_videos/test.mp4")

    def test_inactive_video_uses_default(self):
        self.header.video = "menu/header_videos/test.mp4"
        self.header.save()
        self.assertNotContains(self.client.get(self.url), 'class="menu-header-video"')

    def test_upload_validation(self):
        invalid = SimpleUploadedFile("bad.mp4", b"not a video")
        form = MenuHeaderVideoForm({"is_active": True}, {"video": invalid})
        self.assertFalse(form.is_valid())
        self.assertIn("video", form.errors)
        form = MenuHeaderVideoForm({"is_active": True})
        self.assertFalse(form.is_valid())
        valid_header = SimpleUploadedFile("clip.mp4", b"\x00\x00\x00\x18ftypisom")
        form = MenuHeaderVideoForm({"is_active": True}, {"video": valid_header})
        self.assertTrue(form.is_valid(), form.errors)
