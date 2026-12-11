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


import importlib
import inspect
import logging
from configparser import ConfigParser

from ooresults.plugins.classes.upload import Upload


def import_upload_plugins(plugins: list[str], config: ConfigParser):
    for plugin in list(dict.fromkeys(plugins)):
        try:
            module = importlib.import_module(plugin)
            for _, cls in inspect.getmembers(module, inspect.isclass):
                if (
                    issubclass(cls, Upload)
                    and cls is not Upload
                    and cls.__module__ == module.__name__
                    and cls.__subclasses__() == []
                    and not inspect.isabstract(cls)
                ):
                    upl = cls(config=config)
                    if name := upl.name():
                        logging.info(f'Plugin "{plugin}": Upload target "{name}" added')
                        upload.append(upl)
        except ModuleNotFoundError:
            logging.error(f'Plugin "{plugin}": Module not found')
        except ImportError:
            logging.error(f'Plugin "{plugin}": Import error')


upload: list[Upload] = []
