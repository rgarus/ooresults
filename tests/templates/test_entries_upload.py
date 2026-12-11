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


from datetime import date

import pytest

from ooresults.otypes.event_type import EventType
from ooresults.utils import render
from tests.templates.conftest import Html


@pytest.fixture()
def event() -> EventType:
    return EventType(
        id=3,
        name="Test-Lauf 1",
        date=date(year=2023, month=12, day=29),
        key=None,
        publish=False,
        series=None,
        fields=[],
    )


def test_upload_dialog(event: EventType) -> None:
    html = Html(text=render.entries_upload(event=event, upload_names=["Example Cup"]))
    div = html.find(path=".//div[@id='entr.uploadDialog']")
    assert div.attrib["class"] == "modal"

    assert html.find(path=".//input[@id='entr_radio_upload_0']") is not None
    assert html.find(path=".//input[@name='entr_upload']") is not None
    assert html.find(path=".//input[@value='0']") is not None
    label = html.find(path=".//label[@for='entr_radio_upload_0']")
    assert label.text == "Upload to Example Cup"


def test_upload_confirm_dialog(event: EventType) -> None:
    html = Html(text=render.entries_upload(event=event, upload_names=["Example Cup"]))
    div = html.find(path=".//div[@id='entr.uploadConfirmDialog']")
    assert div.attrib["class"] == "modal-confirm"
    assert div.find(path=".//span[@id='entr.uploadConfirmName']") is not None

    b = html.find(path=".//div[@id='entr.uploadConfirmDialog']//b")
    assert b.text == "Test-Lauf 1"
