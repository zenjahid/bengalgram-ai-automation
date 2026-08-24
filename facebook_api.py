"""
facebook_page_api.py

Facebook Page API helper with:
- Text posts
- Image uploads
- Image URL posts
- Video uploads
- First comment support
- Page info lookup
- Recent posts lookup
"""

import os
import time
from pathlib import Path

import requests


class FacebookPagePoster:
    BASE_URL = "https://graph.facebook.com/v25.0"

    def __init__(self, page_id: str, access_token: str):
        self.page_id = page_id
        self.access_token = access_token

    @property
    def endpoint(self):
        return f"{self.BASE_URL}/{self.page_id}"

    def _params(self, **kwargs):
        params = {
            "access_token": self.access_token
        }
        params.update(kwargs)
        return params

    def _extract_post_id(self, response):
        return response.get("post_id") or response.get("id")

    def _post(self, url, **data):
        try:
            response = requests.post(
                url,
                data=data,
                timeout=60
            )

            return response.json()

        except Exception as e:
            return {
                "error": str(e)
            }

    # ==================================================
    # COMMENTS
    # ==================================================

    def comment_on_post(self, post_id: str, message: str):
        url = f"{self.BASE_URL}/{post_id}/comments"

        return self._post(
            url,
            **self._params(
                message=message
            )
        )

    def _comment_with_retry(
        self,
        post_id: str,
        comment: str,
        retries: int = 5,
        delay: int = 3
    ):
        """
        Useful for photos/videos where FB may take
        a few seconds before comments are accepted.
        """

        for attempt in range(retries):
            result = self.comment_on_post(
                post_id,
                comment
            )

            if "error" not in result:
                return result

            time.sleep(delay)

        return result

    # ==================================================
    # TEXT POSTS
    # ==================================================

    def post_text(
        self,
        message: str,
        first_comment: str | None = None
    ):
        url = f"{self.endpoint}/feed"

        result = self._post(
            url,
            **self._params(
                message=message
            )
        )

        if first_comment:
            post_id = self._extract_post_id(result)

            if post_id:
                result["comment_result"] = (
                    self.comment_on_post(
                        post_id,
                        first_comment
                    )
                )

        return result

    # ==================================================
    # IMAGE URL POSTS
    # ==================================================

    def post_image_url(
        self,
        image_url: str,
        caption: str = "",
        first_comment: str | None = None
    ):
        url = f"{self.endpoint}/photos"

        result = self._post(
            url,
            **self._params(
                url=image_url,
                caption=caption
            )
        )

        if first_comment:
            post_id = self._extract_post_id(result)

            if post_id:
                result["comment_result"] = (
                    self._comment_with_retry(
                        post_id,
                        first_comment
                    )
                )

        return result

    # ==================================================
    # IMAGE FILE POSTS
    # ==================================================

    def post_image(
        self,
        file_path: str,
        caption: str = "",
        first_comment: str | None = None
    ):
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Image not found: {file_path}"
            )

        url = f"{self.endpoint}/photos"

        with open(path, "rb") as f:
            response = requests.post(
                url,
                files={
                    "source": f
                },
                data=self._params(
                    caption=caption
                ),
                timeout=300
            )

        result = response.json()

        if first_comment:
            post_id = self._extract_post_id(result)

            if post_id:
                result["comment_result"] = (
                    self._comment_with_retry(
                        post_id,
                        first_comment
                    )
                )

        return result

    # ==================================================
    # VIDEO POSTS
    # ==================================================

    def post_video(
        self,
        file_path: str,
        description: str = "",
        first_comment: str | None = None
    ):
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Video not found: {file_path}"
            )

        url = f"{self.endpoint}/videos"

        with open(path, "rb") as f:
            response = requests.post(
                url,
                files={
                    "source": f
                },
                data=self._params(
                    description=description
                ),
                timeout=1800
            )

        result = response.json()

        if first_comment:
            post_id = self._extract_post_id(result)

            if post_id:
                result["comment_result"] = (
                    self._comment_with_retry(
                        post_id,
                        first_comment
                    )
                )

        return result

    # ==================================================
    # UTILITIES
    # ==================================================

    def get_page_info(self):
        url = self.endpoint

        return requests.get(
            url,
            params=self._params(
                fields="name,followers_count,fan_count"
            ),
            timeout=30
        ).json()

    def get_posts(self, limit=10):
        url = f"{self.endpoint}/feed"

        return requests.get(
            url,
            params=self._params(
                limit=limit
            ),
            timeout=30
        ).json()


# ======================================================
# EXAMPLES
# ======================================================

if __name__ == "__main__":

    from dotenv import load_dotenv

    load_dotenv()

    PAGE_ID = os.getenv("FACEBOOK_PAGE_ID")
    ACCESS_TOKEN = os.getenv(
        "FACEBOOK_PAGE_ACCESS_TOKEN"
    )

    if not PAGE_ID or not ACCESS_TOKEN:
        print(
            "Missing FACEBOOK_PAGE_ID "
            "or FACEBOOK_PAGE_ACCESS_TOKEN"
        )
        raise SystemExit(1)

    poster = FacebookPagePoster(
        page_id=PAGE_ID,
        access_token=ACCESS_TOKEN
    )

    # ==========================================
    # PAGE INFO
    # ==========================================

    print("\n=== PAGE INFO ===")

    page_info = poster.get_page_info()

    print(page_info)

    # ==========================================
    # TEXT POST + COMMENT
    # ==========================================

    print("\n=== TEXT POST ===")

    text_post = poster.post_text(
        message="Hello from Python 🚀",
        first_comment=(
            "This is the first comment 👇"
        )
    )

    print(text_post)

    # ==========================================
    # IMAGE FILE + COMMENT
    # ==========================================

    # Uncomment if photo.jpg exists

    # image_post = poster.post_image(
    #     file_path="photo.jpg",
    #     caption="Uploaded image 📸",
    #     first_comment="Image first comment 👇"
    # )
    #
    # print(image_post)

    # ==========================================
    # IMAGE URL + COMMENT
    # ==========================================

    # image_url_post = poster.post_image_url(
    #     image_url="https://picsum.photos/1200/800",
    #     caption="Image from URL",
    #     first_comment="Comment on URL image 👇"
    # )
    #
    # print(image_url_post)

    # ==========================================
    # VIDEO + COMMENT
    # ==========================================

    # Uncomment if video.mp4 exists

    # video_post = poster.post_video(
    #     file_path="video.mp4",
    #     description="Video upload 🎥",
    #     first_comment="Video first comment 👇"
    # )
    #
    # print(video_post)

    # ==========================================
    # COMMENT ON EXISTING POST
    # ==========================================

    # existing_post_id = "123456789_987654321"
    #
    # comment_result = poster.comment_on_post(
    #     existing_post_id,
    #     "Manual comment added via API"
    # )
    #
    # print(comment_result)

    # ==========================================
    # RECENT POSTS
    # ==========================================

    print("\n=== RECENT POSTS ===")

    posts = poster.get_posts(limit=5)

    for post in posts.get("data", []):
        print(post["id"])
