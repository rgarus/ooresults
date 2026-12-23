# Copyright (C) 2026 Arist Kozhevnikov
#
# This file is part of the ooresults Python package, a software to
# compute results of orienteering events.
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.


"""Upload of an IOF 3.0 ResultList to a remote server.

The receiving server (e.g. the website of a cup series) gets a POST request
with the ResultList as body and the token of the [Upload] section of the
configuration file in the header "X-Upload-Token". It answers with a JSON
object:

    {"ok": true, "message": "...", "review_url": "https://..."}

"review_url" is optional. It is shown as a link, for example to a page where
the uploaded results are checked before they are taken over.
"""


import configparser
import dataclasses
import logging
from typing import Self
from urllib.parse import urlsplit

import requests
from lxml import etree
from lxml.builder import E

from ooresults.plugins.classes.upload import Answer
from ooresults.plugins.classes.upload import Upload


SECTION = "Upload"
TOKEN_HEADER = "X-Upload-Token"

# (connect timeout, read timeout) in seconds
TIMEOUT = (10, 60)

MAX_MESSAGE_LENGTH = 500


@dataclasses.dataclass(frozen=True)
class ResultAnswer(Answer):
    ok: bool
    message: str

    def to_html(self) -> str:
        c = E.div()
        if self.ok:
            c.append(E.p(f"Upload successful ({self.message})"))
        else:
            c.append(E.p(f"Upload failed ({self.message})", style="color: red"))
        return etree.tostring(c, encoding="unicode")


class ResultUpload(Upload):
    def __init__(self, url: str, token: str, name: str) -> None:
        self._url = url
        self._token = token
        self._name = name

    @classmethod
    def plugins(cls, config: configparser.ConfigParser) -> list[Self]:
        #  [Upload]
        #  url = https://www.example.org/import.php
        #  token = secret
        #  name = Example Cup
        #
        if not config.has_section(SECTION):
            return []

        # raw: a token may contain "%" characters
        url = config.get(SECTION, "url", raw=True, fallback="").strip()
        token = config.get(SECTION, "token", raw=True, fallback="").strip()
        name = config.get(SECTION, "name", raw=True, fallback="").strip()
        if url == "":
            return []

        try:
            parts = urlsplit(url)
            scheme, hostname = parts.scheme, parts.hostname
        except ValueError:
            scheme, hostname = "", None

        if hostname is None or scheme not in ("http", "https"):
            raise RuntimeError(
                f"Value of 'url' in section [{SECTION}] must be an address starting with 'https://'"
            )
        if scheme == "http" and hostname not in ("localhost", "127.0.0.1", "::1"):
            raise RuntimeError(
                f"Value of 'url' in section [{SECTION}] must start with 'https://' (the token must not be sent unencrypted)"
            )

        if token == "":
            raise RuntimeError(f"Section [{SECTION}] requires a value for 'token'")
        if not name:
            name = hostname

        logging.info(f"Upload of results to {url} enabled")
        return [cls(url=url, token=token, name=name)]

    def name(self) -> str:
        return self._name

    def upload(self, content: bytes) -> ResultAnswer:
        """Send content (an IOF 3.0 ResultList) to the upload target."""
        host = urlsplit(self._url).hostname
        logging.info(f"Upload of results to {self._url} ({len(content)} bytes)")
        try:
            r = requests.post(
                url=self._url,
                data=content,
                headers={
                    "Content-Type": "application/xml; charset=utf-8",
                    "Accept": "application/json",
                    TOKEN_HEADER: self._token,
                },
                timeout=TIMEOUT,
                # a redirect would turn the POST request into a GET request
                # or send the token to another server
                allow_redirects=False,
            )
        except requests.exceptions.Timeout:
            answer = ResultAnswer(ok=False, message=f"No answer from {host} (timeout)")
        except requests.exceptions.SSLError as e:
            answer = ResultAnswer(ok=False, message=f"TLS error for {host}: {e}")
        except requests.exceptions.ConnectionError:
            answer = ResultAnswer(ok=False, message=f"Cannot connect to {host}")
        except requests.exceptions.RequestException as e:
            answer = ResultAnswer(ok=False, message=f"{e}")
        else:
            if r.is_redirect:
                location = r.headers.get("Location", "")
                answer = ResultAnswer(
                    ok=False,
                    message=f"{host} redirects to {location}",
                )
            else:
                answer = ResultAnswer(
                    ok=r.ok,
                    message=f"HTTP {r.status_code}: {r.reason} for url {r.url}",
                )

        logging.info(f"Upload of results: ok={answer.ok}, message={answer.message}")
        return answer
