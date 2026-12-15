# src/loaders/codal/api_client.py

import requests
import time

from config.settings import (
    BRSAPI_KEY,
    CODAL_API_BASE_URL,
    API_CONNECT_TIMEOUT,
    API_READ_TIMEOUT,
    MAX_RETRIES,
    RETRY_BACKOFF,
    REQUEST_HEADERS
)


class CodalAPIClient:

    def __init__(self):

        self.session = requests.Session()

        self.session.headers.update(
            REQUEST_HEADERS
        )

    def get_announcements(
        self,
        symbol=None,
        company=None,
        title=None,
        date_start=None,
        date_end=None,
        date_field="date_send",
        page=1
    ):

        params = {
            "key": BRSAPI_KEY,
            "l18": symbol or "",
            "l30": company or "",
            "title": title or "",
            "date_start": date_start or "",
            "date_end": date_end or "",
            "date_field": date_field,
            "page": str(page)
        }

        params = {key: value for key, value in params.items() if value != ""}

        for attempt in range(MAX_RETRIES):

            try:

                response = self.session.get(
                    CODAL_API_BASE_URL,
                    params=params,
                    timeout=(
                        API_CONNECT_TIMEOUT,
                        API_READ_TIMEOUT
                    )
                )

                # Print HTTP status
                print("HTTP Status:", response.status_code)

                # Try to parse JSON response
                try:
                    result = response.json()

                except ValueError:
                    print("Invalid JSON response:")
                    print(response.text[:2000])
                    response.raise_for_status()
                    raise

                
                # Handle unsuccessful HTTP response
                if not response.ok:

                    print("API Response:")
                    print({
                        k: v for k, v in result.items()
                        if k not in ("account",)
                    } if isinstance(result, dict) else result)

                    response.raise_for_status()
                
                if not isinstance(result, dict):
                    raise ValueError(
                        "Invalid API response structure."
                    )

                if not result.get("successful", False):

                    raise RuntimeError(
                        result.get(
                            "message_error",
                            "Unknown API error"
                        )
                    )

                return result

            except (
                requests.Timeout,
                requests.ConnectionError
            ):

                if attempt == MAX_RETRIES - 1:
                    raise

            except requests.HTTPError as error:

                status_code = (
                    error.response.status_code
                    if error.response is not None
                    else None
                )

                if status_code not in (
                    429, 500, 502, 503, 504
                ):
                    raise

                if attempt == MAX_RETRIES - 1:
                    raise

            except ValueError:
                # Invalid JSON should not be retried blindly.
                raise

            time.sleep(
                RETRY_BACKOFF * (attempt + 1)
            )

    def close(self):

        self.session.close()

    def __enter__(self):

        return self

    def __exit__(self, exc_type, exc_val, exc_tb):

        self.close()