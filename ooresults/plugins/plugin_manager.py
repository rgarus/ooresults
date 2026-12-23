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
    for module in list(dict.fromkeys(plugins)):
        try:
            _module = importlib.import_module(module)
            logging.info(f'Plugin "{module}": Import successful')

            for _, cls in inspect.getmembers(_module, inspect.isclass):
                if (
                    issubclass(cls, Upload)
                    and cls is not Upload
                    and cls.__module__ == _module.__name__
                    and cls.__subclasses__() == []
                    and not inspect.isabstract(cls)
                ):
                    logging.info(
                        f'Plugin "{module}": Upload subclass {cls.__name__} found'
                    )
                    p_list = cls.plugins(config=config)
                    if p_list == []:
                        logging.error(f'Plugin "{module}": No Upload target defined')
                    for p in p_list:
                        if name := p.name():
                            logging.info(
                                f'Plugin "{module}": Upload target "{name}" added'
                            )
                            upload.append(p)
        except ModuleNotFoundError:
            logging.error(f'Plugin "{module}": Module not found')
        except ImportError:
            logging.error(f'Plugin "{module}": Import error')


upload: list[Upload] = []
