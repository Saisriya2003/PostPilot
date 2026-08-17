import unittest
import os
import tempfile
from unittest.mock import AsyncMock, patch, MagicMock
import httpx

from app.integrations.meta_client import MetaClient
from app.integrations.linkedin_client import LinkedInClient


class TestPhase6PublishingFixes(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.meta_client = MetaClient(platform="facebook")
        self.linkedin_client = LinkedInClient()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.dummy_video_path = os.path.join(self.temp_dir.name, "test_video.mp4")
        with open(self.dummy_video_path, "wb") as f:
            f.write(b"\x00\x00\x00\x1cftypisom\x00\x00\x02\x00isomiso2mp41")

    def tearDown(self):
        self.temp_dir.cleanup()

    # ================= FACEBOOK TESTS =================

    def test_facebook_scopes_contain_pages_manage_posts(self):
        """Verify pages_manage_posts scope is present in FACEBOOK_SCOPES."""
        self.assertIn("pages_manage_posts", MetaClient.FACEBOOK_SCOPES)
        self.assertIn("pages_show_list", MetaClient.FACEBOOK_SCOPES)
        self.assertIn("pages_read_engagement", MetaClient.FACEBOOK_SCOPES)

    def test_facebook_error_parsing(self):
        """Verify Graph API JSON errors are parsed into human readable messages without exposing secrets."""
        response_json = {
            "error": {
                "message": "(#200) If posting to a Page, requires pages_read_engagement and pages_manage_posts",
                "type": "OAuthException",
                "code": 200,
                "error_subcode": 2834041
            }
        }
        mock_resp = MagicMock(spec=httpx.Response)
        mock_resp.status_code = 400
        mock_resp.reason_phrase = "Bad Request"
        mock_resp.json.return_value = response_json

        err = MetaClient._parse_facebook_error(mock_resp)
        self.assertIsInstance(err, ValueError)
        self.assertIn("Facebook publishing failed. Reason:", str(err))
        self.assertIn("pages_manage_posts", str(err))

    @patch("httpx.AsyncClient.post")
    async def test_facebook_successful_video_upload(self, mock_post):
        """Verify successful Facebook video upload."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"id": "123456789_fb_video"}
        mock_post.return_value = mock_resp

        result = await self.meta_client.post_facebook_video(
            page_id="545826531958179",
            access_token="test_token",
            video_path=self.dummy_video_path,
            description="Test FB video"
        )
        self.assertEqual(result["post_id"], "123456789_fb_video")
        self.assertIn("facebook.com", result["facebook_url"])

    # ================= LINKEDIN TESTS =================

    def test_linkedin_scopes_contain_w_member_social(self):
        """Verify w_member_social scope is present in LinkedIn SCOPES."""
        self.assertIn("w_member_social", LinkedInClient.SCOPES)
        self.assertIn("openid", LinkedInClient.SCOPES)
        self.assertIn("profile", LinkedInClient.SCOPES)
        self.assertIn("email", LinkedInClient.SCOPES)

    def test_linkedin_error_parsing(self):
        """Verify LinkedIn JSON errors are parsed into user friendly permission error messages."""
        response_json = {
            "serviceErrorCode": 100,
            "message": "Not enough permissions to access: POST /ugcPosts",
            "status": 403
        }
        mock_resp = MagicMock(spec=httpx.Response)
        mock_resp.status_code = 403
        mock_resp.reason_phrase = "Forbidden"
        mock_resp.json.return_value = response_json

        err = LinkedInClient._parse_linkedin_error(mock_resp)
        self.assertIsInstance(err, ValueError)
        self.assertIn("LinkedIn publishing failed. Reason: Not enough permissions to publish.", str(err))
        self.assertIn("Share on LinkedIn", str(err))

    @patch("httpx.AsyncClient.post")
    async def test_linkedin_successful_text_publish(self, mock_post):
        """Verify successful LinkedIn text post creation."""
        mock_resp = MagicMock()
        mock_resp.status_code = 201
        mock_resp.json.return_value = {"id": "urn:li:ugcPost:987654321"}
        mock_post.return_value = mock_resp

        result = await self.linkedin_client.create_text_post(
            access_token="test_token",
            user_id="12345",
            text="Hello LinkedIn"
        )
        self.assertEqual(result["post_id"], "urn:li:ugcPost:987654321")

    @patch("httpx.AsyncClient.post")
    async def test_linkedin_successful_image_publish(self, mock_post):
        """Verify successful LinkedIn image post creation."""
        mock_resp = MagicMock()
        mock_resp.status_code = 201
        mock_resp.json.return_value = {"id": "urn:li:ugcPost:888777666"}
        mock_post.return_value = mock_resp

        result = await self.linkedin_client.create_image_post(
            access_token="test_token",
            user_id="12345",
            text="Hello image",
            image_url="https://example.com/img.jpg"
        )
        self.assertEqual(result["post_id"], "urn:li:ugcPost:888777666")

    @patch("httpx.AsyncClient.get")
    @patch("httpx.AsyncClient.put")
    @patch("httpx.AsyncClient.post")
    async def test_linkedin_successful_video_upload_pipeline(self, mock_post, mock_put, mock_get):
        """Verify full 5-step LinkedIn video upload pipeline."""
        # Step 1: registerUpload response
        reg_resp = MagicMock()
        reg_resp.status_code = 200
        reg_resp.json.return_value = {
            "value": {
                "asset": "urn:li:digitalmediaAsset:C5605B123",
                "uploadMechanism": {
                    "com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest": {
                        "uploadUrl": "https://upload.linkedin.com/video-chunk"
                    }
                }
            }
        }
        # Step 4: ugcPost response
        ugc_resp = MagicMock()
        ugc_resp.status_code = 201
        ugc_resp.json.return_value = {"id": "urn:li:ugcPost:video12345"}

        mock_post.side_effect = [reg_resp, ugc_resp]

        # Step 2: PUT upload response
        put_resp = MagicMock()
        put_resp.status_code = 201
        mock_put.return_value = put_resp

        # Step 3: GET asset polling response
        asset_resp = MagicMock()
        asset_resp.status_code = 200
        asset_resp.json.return_value = {"status": "AVAILABLE", "recipes": [{"status": "AVAILABLE"}]}
        mock_get.return_value = asset_resp

        result = await self.linkedin_client.create_video_post(
            access_token="test_token",
            user_id="12345",
            text="LinkedIn Video Test",
            video_path=self.dummy_video_path,
            poll_interval=0
        )
        self.assertEqual(result["post_id"], "urn:li:ugcPost:video12345")
        self.assertEqual(result["asset_urn"], "urn:li:digitalmediaAsset:C5605B123")

    @patch("httpx.AsyncClient.post")
    async def test_linkedin_video_register_upload_failure_handling(self, mock_post):
        """Verify error handling when registerUpload fails."""
        reg_resp = MagicMock()
        reg_resp.status_code = 403
        reg_resp.json.return_value = {"message": "Not enough permissions to access: POST /assets", "status": 403}
        mock_post.return_value = reg_resp

        with self.assertRaises(ValueError) as ctx:
            await self.linkedin_client.create_video_post(
                access_token="test_token",
                user_id="12345",
                text="Fail test",
                video_path=self.dummy_video_path
            )
        self.assertIn("Not enough permissions", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
