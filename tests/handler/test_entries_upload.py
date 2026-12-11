# Copyright (C) 2022 Rainer Garus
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


import io
import urllib.parse
from collections.abc import Iterator
from unittest import mock
from unittest.mock import Mock
from unittest.mock import patch
from unittest.mock import sentinel

import bottle
import pytest

from ooresults import model
from ooresults.handler import entries
from ooresults.imports.iof import iof_result_list
from ooresults.plugins import plugin_manager
from ooresults.plugins.classes import upload
from ooresults.repo.repo import EventNotFoundError


def bind_form(data: dict[str, str]) -> None:
    default = {"event_id": "", "view": "entries", "entr_upload": "0"}
    body = urllib.parse.urlencode(default | data).encode()
    bottle.request.bind(
        {
            "REQUEST_METHOD": "POST",
            "PATH_INFO": "/club/delete",
            "CONTENT_TYPE": "application/x-www-form-urlencoded",
            "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": io.BytesIO(body),
        }
    )


@pytest.fixture
def mock_uploads() -> Iterator[list[Mock]]:
    mocks = []
    for i in range(3):
        mock_a = mock.create_autospec(spec=upload.Answer, spec_set=True, instance=True)
        mock_a.to_html.return_value = sentinel.to_html

        mock_u = mock.create_autospec(spec=upload.Upload, spec_set=True, instance=True)
        mock_u.name.return_value = sentinel.name
        mock_u.upload.return_value = mock_a
        mocks.append(mock_u)

    with patch.object(target=plugin_manager, attribute="upload", new=mocks):
        yield mocks


def test_handler_upload_not_configured() -> None:
    bind_form(data={"event_id": "3"})

    with patch.object(target=plugin_manager, attribute="upload", new=[]):
        response = entries.post_upload()
    assert isinstance(response, bottle.HTTPResponse)
    assert response.status_code == 409


def test_handler_upload_without_selected_event(mock_uploads: list[Mock]) -> None:
    bind_form(data={"event_id": "null"})

    response = entries.post_upload()

    for mock_upload in mock_uploads:
        mock_upload.assert_not_called()
    assert isinstance(response, bottle.HTTPResponse)
    assert response.status_code == 409
    assert response.body == "No event selected"


def test_handler_upload_event_deleted(mock_uploads: list[Mock]) -> None:
    bind_form(data={"event_id": "3"})

    mock_results = mock.create_autospec(
        spec=model.results.event_class_results,
        spec_set=True,
        side_effect=EventNotFoundError,
    )
    with (
        patch.object(
            target=entries.model.results,
            attribute="event_class_results",
            new=mock_results,
        ),
    ):
        response = entries.post_upload()

    mock_results.assert_called_once_with(event_id=3)
    for mock_upload in mock_uploads:
        mock_upload.assert_not_called()
    assert isinstance(response, bottle.HTTPResponse)
    assert response.status_code == 409
    assert response.body == "Event deleted"


@pytest.mark.parametrize("index", [0, 1, 2])
def test_handler_upload_sends_iof_result_list(
    index: int, mock_uploads: list[Mock]
) -> None:
    bind_form(data={"event_id": "3", "entr_upload": f"{index}"})

    EVENT = sentinel.event
    CLASS_RESULTS = sentinel.class_results
    CONTENT = sentinel.content

    mock_results = mock.create_autospec(
        spec=model.results.event_class_results,
        spec_set=True,
        return_value=(EVENT, CLASS_RESULTS),
    )
    mock_create_list = mock.create_autospec(
        spec=iof_result_list.create_result_list,
        spec_set=True,
        return_value=CONTENT,
    )
    with (
        patch.object(
            target=entries.model.results,
            attribute="event_class_results",
            new=mock_results,
        ),
        patch.object(
            target=entries.iof_result_list,
            attribute="create_result_list",
            new=mock_create_list,
        ),
    ):
        response = entries.post_upload()

    mock_results.assert_called_once_with(event_id=3)
    mock_create_list.assert_called_once_with(event=EVENT, class_results=CLASS_RESULTS)
    for i, mock_upload in enumerate(mock_uploads):
        if i == index:
            mock_upload.upload.assert_called_once_with(content=CONTENT)
            mock_upload.upload.return_value.to_html.assert_called_once_with()
        else:
            mock_upload.assert_not_called()
    assert response is sentinel.to_html
