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


from abc import ABC
from abc import abstractmethod
from configparser import ConfigParser


class Answer(ABC):
    """Abstract class for the response of uploading a ResultList to a remote server."""

    @abstractmethod
    def to_html(self) -> str:
        raise NotImplementedError


class Upload(ABC):
    """Abstract class to upload an IOF 3.0 ResultList to a remote server."""

    @abstractmethod
    def __init__(self, config: ConfigParser) -> None:
        raise NotImplementedError

    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def upload(self, content: bytes) -> Answer:
        raise NotImplementedError
