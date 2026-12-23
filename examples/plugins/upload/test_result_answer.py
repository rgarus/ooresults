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


from tests.templates.conftest import Html

from .result_upload import ResultAnswer


def test_render_answer_if_ok_is_true() -> None:
    answer = ResultAnswer(ok=True, message="test")

    html = Html(text=answer.to_html())
    p_list = html.findall(path=".//div/p")
    assert len(p_list) == 1
    assert p_list[0].text == "Upload successful (test)"


def test_render_answer_if_ok_is_false() -> None:
    answer = ResultAnswer(ok=False, message="test")

    html = Html(text=answer.to_html())
    p_list = html.findall(path=".//div/p")
    assert len(p_list) == 1
    assert p_list[0].text == "Upload failed (test)"
