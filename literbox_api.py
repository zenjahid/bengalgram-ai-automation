import os
import time
import math
import requests


class LitterboxClient:

    LITTERBOX_API = "https://litterbox.catbox.moe/resources/internals/api.php"
    VALID_TIMES = ["1h", "12h", "24h", "72h"]
    fileNameLength=16

    def __init__(self):
        self.max_retries = int(os.environ.get("ANALYSIS_AI_RETRY_TIME", "30"))

    def upload_file(self, filepath: str, expire_time: str = "24h") -> str:
        if expire_time not in self.VALID_TIMES:
            raise ValueError(f"Invalid expire_time '{expire_time}'. Must be one of {self.VALID_TIMES}")

        last_error = None
        for attempt in range(self.max_retries):
            try:
                with open(filepath, "rb") as f:
                    files = {"fileToUpload": f}
                    data = {"reqtype": "fileupload", "time": expire_time,"fileNameLength":self.fileNameLength}
                    response = requests.post(self.LITTERBOX_API, files=files, data=data, timeout=120)
                    response.raise_for_status()

                url = response.text.strip()
                if url.startswith("https://"):
                    return url
                raise RuntimeError(f"Unexpected response from Litterbox: {response.text}")

            except Exception as e:
                last_error = e
                delay = math.log(attempt + 2) * 2
                time.sleep(delay)

        raise RuntimeError(f"Litterbox upload failed after {self.max_retries} retries: {last_error}")
