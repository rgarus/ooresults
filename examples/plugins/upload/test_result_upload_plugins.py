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


import pathlib

import pytest

from ooresults import configuration

from .result_upload import ResultUpload


SECTION = "Upload"


def make_config(path: pathlib.Path, upload_section: str) -> configuration.Config:
    with open(path / "config.ini", "w", encoding="utf-8") as f:
        f.write(upload_section)
    return configuration.Config(path=path)


def test_configuration_upload_default_is_none(tmp_path: pathlib.Path) -> None:
    c = make_config(path=tmp_path, upload_section="")
    plugins = ResultUpload.plugins(config=c.config)
    assert plugins == []


def test_configuration_upload_is_read(tmp_path: pathlib.Path) -> None:
    c = make_config(
        path=tmp_path,
        upload_section=(
            f"[{SECTION}]\n"
            "url = https://www.example.org/cup_import.php\n"
            "token = a%b:c\n"
            "name = Example Cup\n"
        ),
    )
    plugins = ResultUpload.plugins(config=c.config)
    assert len(plugins) == 1
    assert plugins[0]._url == "https://www.example.org/cup_import.php"
    assert plugins[0]._token == "a%b:c"
    assert plugins[0]._name == "Example Cup"


def test_configuration_upload_name_defaults_to_hostname(tmp_path: pathlib.Path) -> None:
    c = make_config(
        path=tmp_path,
        upload_section=(
            f"[{SECTION}]\n"
            "url = https://www.example.org/cup_import.php\n"
            "token = secret\n"
        ),
    )
    plugins = ResultUpload.plugins(config=c.config)
    assert len(plugins) == 1
    assert plugins[0]._url == "https://www.example.org/cup_import.php"
    assert plugins[0]._token == "secret"
    assert plugins[0]._name == "www.example.org"


def test_configuration_upload_without_url_is_disabled(tmp_path: pathlib.Path) -> None:
    c = make_config(
        path=tmp_path,
        upload_section=f"[{SECTION}]\nurl =\ntoken = secret\n",
    )
    plugins = ResultUpload.plugins(config=c.config)
    assert plugins == []


@pytest.mark.parametrize(
    "url",
    [
        "http://www.example.org/cup_import.php",
        "ftp://www.example.org/cup_import.php",
        "www.example.org/cup_import.php",
    ],
)
def test_configuration_upload_url_must_use_https(
    tmp_path: pathlib.Path, url: str
) -> None:
    with pytest.raises(RuntimeError, match="https://"):
        c = make_config(
            path=tmp_path,
            upload_section=f"[{SECTION}]\nurl = {url}\ntoken = secret\n",
        )
        ResultUpload.plugins(config=c.config)


def test_configuration_upload_http_is_allowed_for_localhost(
    tmp_path: pathlib.Path,
) -> None:
    c = make_config(
        path=tmp_path,
        upload_section=f"[{SECTION}]\nurl = http://localhost:8000/cup_import.php\ntoken = secret\n",
    )
    plugins = ResultUpload.plugins(config=c.config)
    assert len(plugins) == 1
    assert plugins[0]._url == "http://localhost:8000/cup_import.php"
    assert plugins[0]._token == "secret"
    assert plugins[0]._name == "localhost"


def test_configuration_upload_token_is_required(tmp_path: pathlib.Path) -> None:
    with pytest.raises(RuntimeError, match="token"):
        c = make_config(
            path=tmp_path,
            upload_section=f"[{SECTION}]\nurl = https://www.example.org/cup_import.php\n",
        )
        ResultUpload.plugins(config=c.config)
