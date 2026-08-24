"""
instagram_api.py

Instagram Graph API helper with:
- Image posts (URL)
- Video / Reels posts
- First comment support
- Comment retry logic
- Profile lookup
- Recent media lookup
"""

import time
import requests


class InstagramPoster:
    BASE_URL = "https://graph.facebook.com/v23.0"

    def __init__(self, ig_user_id: str, access_token: str):
        self.ig_user_id = ig_user_id
        self.access_token = access_token

    # ==================================================
    # CORE HELPERS
    # ==================================================

    @property
    def endpoint(self):
        return f"{self.BASE_URL}/{self.ig_user_id}"

    def _params(self, **kwargs):
        params = {"access_token": self.access_token}
        params.update(kwargs)
        return params

    def _post(self, url, **data):
        try:
            response = requests.post(url, data=data, timeout=60)
            return response.json()
        except Exception as e:
            return {"error": str(e)}

    def _get(self, url, **params):
        try:
            response = requests.get(url, params=params, timeout=30)
            return response.json()
        except Exception as e:
            return {"error": str(e)}

    def _extract_media_id(self, response: dict):
        return response.get("id")

    # ==================================================
    # COMMENTS
    # ==================================================

    def comment_on_media(self, media_id: str, message: str):
        url = f"{self.BASE_URL}/{media_id}/comments"

        return self._post(
            url,
            **self._params(message=message)
        )

    def _comment_with_retry(
        self,
        media_id: str,
        comment: str,
        retries: int = 5,
        delay: int = 3
    ):
        """
        Instagram may take a few seconds before
        allowing comments after publishing media.
        """

        last_result = None

        for _ in range(retries):
            result = self.comment_on_media(media_id, comment)

            if "error" not in result:
                return result

            last_result = result
            time.sleep(delay)

        return last_result

    # ==================================================
    # IMAGE POSTS
    # ==================================================

    def create_image_container(self, image_url: str, caption: str = ""):
        url = f"{self.endpoint}/media"

        result = self._post(
            url,
            **self._params(
                image_url=image_url,
                caption=caption
            )
        )

        if "id" not in result:
            raise Exception(f"Create image container failed: {result}")

        return result["id"]

    def publish_container(self, creation_id: str):
        url = f"{self.endpoint}/media_publish"

        return self._post(
            url,
            **self._params(creation_id=creation_id)
        )

    def post_image(
        self,
        image_url: str,
        caption: str = "",
        first_comment: str | None = None
    ):
        creation_id = self.create_image_container(image_url, caption)
        result = self.publish_container(creation_id)

        if first_comment:
            media_id = self._extract_media_id(result)

            if media_id:
                result["comment_result"] = self._comment_with_retry(
                    media_id,
                    first_comment
                )

        return result

    # ==================================================
    # VIDEO / REELS POSTS
    # ==================================================

    def create_video_container(self, video_url: str, caption: str = ""):
        url = f"{self.endpoint}/media"

        result = self._post(
            url,
            **self._params(
                media_type="REELS",
                video_url=video_url,
                caption=caption
            )
        )

        if "id" not in result:
            raise Exception(f"Create video container failed: {result}")

        return result["id"]

    def post_video(
        self,
        video_url: str,
        caption: str = "",
        first_comment: str | None = None
    ):
        creation_id = self.create_video_container(video_url, caption)
        result = self.publish_container(creation_id)

        if first_comment:
            media_id = self._extract_media_id(result)

            if media_id:
                result["comment_result"] = self._comment_with_retry(
                    media_id,
                    first_comment
                )

        return result

    # ==================================================
    # UTILITIES
    # ==================================================

    def get_profile(self):
        url = self.endpoint

        return self._get(
            url,
            fields="username,followers_count,media_count",
            access_token=self.access_token
        )

    def get_recent_media(self, limit=10):
        url = f"{self.endpoint}/media"

        return self._get(
            url,
            limit=limit,
            access_token=self.access_token
        )


# ======================================================
# EXAMPLES
# ======================================================

if __name__ == "__main__":

    import os
    from dotenv import load_dotenv

    load_dotenv()

    IG_USER_ID = os.getenv("INSTAGRAM_PROFILE_ID")
    ACCESS_TOKEN = os.getenv("INSTAGEAM_ACCOUNT_ACCESS_TOKEN")

    if not IG_USER_ID or not ACCESS_TOKEN:
        print("Missing IG_USER_ID or ACCESS_TOKEN")
        raise SystemExit(1)

    ig = InstagramPoster(
        ig_user_id=IG_USER_ID,
        access_token=ACCESS_TOKEN
    )

    # ==========================================
    # PROFILE INFO
    # ==========================================

    print("\n=== PROFILE INFO ===")

    profile = ig.get_profile()
    print(profile)

    # ==========================================
    # IMAGE POST + FIRST COMMENT
    # ==========================================

    print("\n=== IMAGE POST ===")

    image_post = ig.post_image(
        # image_url="https://picsum.photos/1200/800",
        image_url="https://litter.catbox.moe/ac4m6euw0gtqgphk.png",
        caption="Hello Instagram 📸",
        first_comment="First comment 👇"
    )

    print(image_post)

    # ==========================================
    # VIDEO POST + FIRST COMMENT
    # ==========================================

    print("\n=== VIDEO POST ===")

    # video_post = ig.post_video(
    #     video_url="https://example.com/video.mp4",
    #     caption="My reel 🔥",
    #     first_comment="Nice reel 👇"
    # )
    #
    # print(video_post)

    # ==========================================
    # RECENT MEDIA
    # ==========================================

    # print("\n=== RECENT MEDIA ===")

    # media = ig.get_recent_media(limit=5)
    # print(media)

    # ==========================================
    # COMMENT ON EXISTING MEDIA
    # ==========================================

    # existing_media_id = "17900000000000000"
    #
    # comment_result = ig.comment_on_media(
    #     existing_media_id,
    #     "Manual comment via API"
    # )
    #
    # print(comment_result)