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


from unittest.mock import Mock
from unittest.mock import patch

import pytest
import requests
from requests.structures import CaseInsensitiveDict

from .result_upload import ResultAnswer
from .result_upload import ResultUpload


URL = "http://127.0.0.1:8080/cup_import.php"
POST = "examples.plugins.upload.result_upload.requests.post"


def target(url: str) -> ResultUpload:
    return ResultUpload(url=url, token="secret", name="Test Cup")


def assert_called(mock_post: Mock) -> None:
    mock_post.assert_called_once_with(
        url=URL,
        data=b"<ResultList/>",
        headers={
            "Content-Type": "application/xml; charset=utf-8",
            "Accept": "application/json",
            "X-Upload-Token": "secret",
        },
        timeout=(10, 60),
        allow_redirects=False,
    )


@pytest.mark.parametrize(
    "code, reason",
    [
        (200, "OK"),
        (400, "Bad Request"),
        (401, "Unauthorized"),
        (500, "Internal Server Error"),
    ],
)
def test_upload_with_http_code(code: int, reason: str) -> None:
    response = requests.Response()
    response.status_code = code
    response.reason = reason
    response.url = URL

    with patch(target=POST, autospec=True, return_value=response) as mock_post:
        answer = target(url=URL).upload(content=b"<ResultList/>")

    assert_called(mock_post=mock_post)
    assert answer == ResultAnswer(
        ok=code < 400,
        message=f"HTTP {code}: {reason} for url {URL}",
    )


def test_upload_does_not_follow_redirects() -> None:
    response = requests.Response()
    response.status_code = 303
    response.reason = "See other"
    response.url = URL
    response.headers = CaseInsensitiveDict(
        {"Location": "https://www.example.org/cup_import.php"}
    )

    with patch(target=POST, autospec=True, return_value=response) as mock_post:
        answer = target(url=URL).upload(content=b"<ResultList/>")

    assert_called(mock_post=mock_post)
    assert answer.ok is False
    assert "redirects to https://www.example.org/cup_import.php" in answer.message


def test_upload_connection_timeout() -> None:
    with patch(
        target=POST, autospec=True, side_effect=requests.ConnectTimeout()
    ) as mock_post:
        answer = target(url=URL).upload(content=b"<ResultList/>")

    assert_called(mock_post=mock_post)
    assert answer == ResultAnswer(
        ok=False, message="No answer from 127.0.0.1 (timeout)"
    )


def test_upload_read_timeout() -> None:
    with patch(
        target=POST, autospec=True, side_effect=requests.ReadTimeout()
    ) as mock_post:
        answer = target(url=URL).upload(content=b"<ResultList/>")

    assert_called(mock_post=mock_post)
    assert answer == ResultAnswer(
        ok=False, message="No answer from 127.0.0.1 (timeout)"
    )


def test_upload_connection_refused() -> None:
    with patch(
        target=POST, autospec=True, side_effect=requests.ConnectionError()
    ) as mock_post:
        answer = target(url=URL).upload(content=b"<ResultList/>")

    assert_called(mock_post=mock_post)
    assert answer == ResultAnswer(
        ok=False,
        message="Cannot connect to 127.0.0.1",
    )
