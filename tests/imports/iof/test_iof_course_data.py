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
from datetime import datetime
from pathlib import Path

import pytest
from lxml import etree

import ooresults
from ooresults.imports.iof import iof_course_data
from ooresults.otypes.class_params import ClassParams
from ooresults.otypes.class_type import ClassInfoType
from ooresults.otypes.course_type import CourseType
from ooresults.otypes.event_type import EventType


schema_file = Path(ooresults.__file__).parent / "schema" / "IOF.xsd"
xml_schema = etree.XMLSchema(etree.parse(str(schema_file)))


def check_document(document: bytes, content: str, t1: datetime, t2: datetime) -> None:
    assert xml_schema.validate(etree.XML(document))
    root_1 = etree.XML(document)
    root_2 = etree.XML(content.encode(encoding="utf8"))

    create_time = root_1.attrib.pop("createTime", None)
    t1 = t1.replace(microsecond=t1.microsecond // 1000 * 1000)
    t2 = t2.replace(microsecond=t2.microsecond // 1000 * 1000)
    assert create_time is not None and t1 <= datetime.fromisoformat(create_time) <= t2

    text_1 = etree.tostring(root_1, encoding="UTF-8", xml_declaration=True)
    text_2 = etree.tostring(root_2, encoding="UTF-8", xml_declaration=True)
    assert text_1 == text_2


def test_import_course_data() -> None:
    content = """\
<?xml version='1.0' encoding='UTF-8'?>
<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0">
  <Event>
    <Name>1. O-Cup 2020</Name>
    <StartTime>
      <Date>2020-02-09</Date>
    </StartTime>
  </Event>
  <RaceCourseData>
    <Course>
      <Name>Bahn A</Name>
      <Length>4800</Length>
      <Climb>120</Climb>
      <CourseControl type="Start">
        <Control>S1</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>101</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>102</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>103</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>104</Control>
      </CourseControl>
      <CourseControl type="Finish">
        <Control>F1</Control>
      </CourseControl>
    </Course>
    <Course>
      <Name>Bahn B</Name>
      <CourseControl type="Start">
        <Control>S1</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>101</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>105</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>106</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>104</Control>
      </CourseControl>
      <CourseControl type="Finish">
        <Control>F1</Control>
      </CourseControl>
    </Course>
  </RaceCourseData>
</CourseData>
"""
    event, courses, class_course = iof_course_data.parse_course_data(
        bytes(content, encoding="utf-8")
    )
    assert event == {
        "name": "1. O-Cup 2020",
        "date": date(year=2020, month=2, day=9),
    }
    assert courses == [
        {
            "name": "Bahn A",
            "length": 4800,
            "climb": 120,
            "controls": ["101", "102", "103", "104"],
        },
        {
            "name": "Bahn B",
            "length": None,
            "climb": None,
            "controls": ["101", "105", "106", "104"],
        },
    ]
    assert class_course == []


def test_import_course_data_with_class_assignment() -> None:
    content = """\
<?xml version='1.0' encoding='UTF-8'?>
<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0">
  <Event>
    <Name>1. O-Cup 2020</Name>
    <StartTime>
      <Date>2020-02-09</Date>
    </StartTime>
  </Event>
  <RaceCourseData>
    <Course>
      <Name>Bahn A</Name>
      <Length>4800</Length>
      <Climb>120</Climb>
      <CourseControl type="Start">
        <Control>S1</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>101</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>102</Control>
      </CourseControl>
      <CourseControl type="Finish">
        <Control>F1</Control>
      </CourseControl>
    </Course>
    <Course>
      <Name>Bahn B</Name>
      <CourseControl type="Start">
        <Control>S1</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>104</Control>
      </CourseControl>
      <CourseControl type="Finish">
        <Control>F1</Control>
      </CourseControl>
    </Course>
    <ClassCourseAssignment>
      <ClassName>Elite Men</ClassName>
      <CourseName>Bahn B</CourseName>
    </ClassCourseAssignment>
    <ClassCourseAssignment>
      <ClassName>Elite Woman</ClassName>
      <CourseName>Bahn A</CourseName>
    </ClassCourseAssignment>
    <ClassCourseAssignment>
      <ClassName>Beginners</ClassName>
    </ClassCourseAssignment>
  </RaceCourseData>
</CourseData>
"""
    event, courses, class_course = iof_course_data.parse_course_data(
        bytes(content, encoding="utf-8")
    )
    assert event == {
        "name": "1. O-Cup 2020",
        "date": date(year=2020, month=2, day=9),
    }
    assert courses == [
        {
            "name": "Bahn A",
            "length": 4800,
            "climb": 120,
            "controls": ["101", "102"],
        },
        {
            "name": "Bahn B",
            "length": None,
            "climb": None,
            "controls": ["104"],
        },
    ]
    assert class_course == [
        {
            "class_name": "Elite Men",
            "course_name": "Bahn B",
        },
        {
            "class_name": "Elite Woman",
            "course_name": "Bahn A",
        },
        {
            "class_name": "Beginners",
            "course_name": None,
        },
    ]


def test_import_course_data_if_event_name_is_missing_then_raise_exception() -> None:
    content = """\
<?xml version='1.0' encoding='UTF-8'?>
<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0">
  <Event/>
  <RaceCourseData/>
</CourseData>
"""
    with pytest.raises(RuntimeError, match="<string>:3:0:ERROR:SCHEMASV"):
        iof_course_data.parse_course_data(bytes(content, encoding="utf-8"))


def test_import_course_data_if_event_name_is_empty_then_raise_exception() -> None:
    content = """\
<?xml version='1.0' encoding='UTF-8'?>
<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0">
  <Event>
      <Name/>
  </Event>
  <RaceCourseData/>
</CourseData>
"""
    with pytest.raises(RuntimeError, match="Event/Name missing or empty"):
        iof_course_data.parse_course_data(bytes(content, encoding="utf-8"))


def test_import_course_data_if_course_name_is_missing_then_raise_exception() -> None:
    content = """\
<?xml version='1.0' encoding='UTF-8'?>
<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0">
  <Event>
    <Name>1. O-Cup 2020</Name>
  </Event>
  <RaceCourseData>
    <Course/>
  </RaceCourseData>
</CourseData>
"""
    with pytest.raises(RuntimeError, match="<string>:7:0:ERROR:SCHEMASV"):
        iof_course_data.parse_course_data(bytes(content, encoding="utf-8"))


def test_import_course_data_if_course_name_is_empty_then_raise_exception() -> None:
    content = """\
<?xml version='1.0' encoding='UTF-8'?>
<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0">
  <Event>
    <Name>1. O-Cup 2020</Name>
  </Event>
  <RaceCourseData>
    <Course>
      <Name/>
      <CourseControl type="Start">
        <Control>S1</Control>
      </CourseControl>
      <CourseControl type="Finish">
        <Control>F1</Control>
      </CourseControl>
    </Course>
  </RaceCourseData></CourseData>
"""
    with pytest.raises(RuntimeError, match="Course/Name missing or empty"):
        iof_course_data.parse_course_data(bytes(content, encoding="utf-8"))


def test_import_course_data_if_class_name_is_missing_then_raise_exception() -> None:
    content = """\
<?xml version='1.0' encoding='UTF-8'?>
<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0">
  <Event>
    <Name>1. O-Cup 2020</Name>
  </Event>
  <RaceCourseData>
    <ClassCourseAssignment/>
  </RaceCourseData>
</CourseData>
"""
    with pytest.raises(RuntimeError, match="<string>:7:0:ERROR:SCHEMASV"):
        iof_course_data.parse_course_data(bytes(content, encoding="utf-8"))


def test_import_course_data_if_class_name_is_empty_then_raise_exception() -> None:
    content = """\
<?xml version='1.0' encoding='UTF-8'?>
<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0">
  <Event>
    <Name>1. O-Cup 2020</Name>
  </Event>
  <RaceCourseData>
    <ClassCourseAssignment>
      <ClassName/>
    </ClassCourseAssignment>
  </RaceCourseData></CourseData>
"""
    with pytest.raises(RuntimeError, match="ClassName missing or empty"):
        iof_course_data.parse_course_data(bytes(content, encoding="utf-8"))


def test_export_course_data() -> None:
    content = """\
<?xml version='1.0' encoding='UTF-8'?>
<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0" creator="ooresults (https://pypi.org/project/ooresults)">
  <Event>
    <Name>1. O-Cup 2020</Name>
    <StartTime>
      <Date>2020-02-09</Date>
    </StartTime>
  </Event>
  <RaceCourseData>
    <Course>
      <Name>Bahn A</Name>
      <Length>4800</Length>
      <Climb>120</Climb>
      <CourseControl type="Start">
        <Control>S1</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>101</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>102</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>103</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>104</Control>
      </CourseControl>
      <CourseControl type="Finish">
        <Control>F1</Control>
      </CourseControl>
    </Course>
    <Course>
      <Name>Bahn B</Name>
      <CourseControl type="Start">
        <Control>S1</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>101</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>105</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>106</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>104</Control>
      </CourseControl>
      <CourseControl type="Finish">
        <Control>F1</Control>
      </CourseControl>
    </Course>
  </RaceCourseData>
</CourseData>
"""
    t1 = datetime.now()
    document = iof_course_data.create_course_data(
        EventType(
            id=1,
            name="1. O-Cup 2020",
            date=date(year=2020, month=2, day=9),
            key=None,
            publish=False,
            series=None,
            fields=[],
        ),
        [
            CourseType(
                id=1,
                event_id=1,
                name="Bahn A",
                length=4800,
                climb=120,
                controls=["101", "102", "103", "104"],
            ),
            CourseType(
                id=2,
                event_id=1,
                name="Bahn B",
                length=None,
                climb=None,
                controls=["101", "105", "106", "104"],
            ),
        ],
        [],
    )
    t2 = datetime.now()
    check_document(document=document, content=content, t1=t1, t2=t2)


def test_export_course_data_with_class_assignment() -> None:
    content = """\
<?xml version='1.0' encoding='UTF-8'?>
<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0" creator="ooresults (https://pypi.org/project/ooresults)">
  <Event>
    <Name>1. O-Cup 2020</Name>
    <StartTime>
      <Date>2020-02-09</Date>
    </StartTime>
  </Event>
  <RaceCourseData>
    <Course>
      <Name>Bahn A</Name>
      <Length>4800</Length>
      <Climb>120</Climb>
      <CourseControl type="Start">
        <Control>S1</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>101</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>102</Control>
      </CourseControl>
      <CourseControl type="Finish">
        <Control>F1</Control>
      </CourseControl>
    </Course>
    <Course>
      <Name>Bahn B</Name>
      <CourseControl type="Start">
        <Control>S1</Control>
      </CourseControl>
      <CourseControl type="Control">
        <Control>104</Control>
      </CourseControl>
      <CourseControl type="Finish">
        <Control>F1</Control>
      </CourseControl>
    </Course>
    <ClassCourseAssignment>
      <ClassName>Elite Men</ClassName>
      <CourseName>Bahn B</CourseName>
    </ClassCourseAssignment>
    <ClassCourseAssignment>
      <ClassName>Elite Woman</ClassName>
      <CourseName>Bahn A</CourseName>
    </ClassCourseAssignment>
    <ClassCourseAssignment>
      <ClassName>Beginners</ClassName>
    </ClassCourseAssignment>
  </RaceCourseData>
</CourseData>
"""
    t1 = datetime.now()
    document = iof_course_data.create_course_data(
        EventType(
            id=1,
            name="1. O-Cup 2020",
            date=date(year=2020, month=2, day=9),
            key=None,
            publish=False,
            series=None,
            fields=[],
        ),
        [
            CourseType(
                id=1,
                event_id=1,
                name="Bahn A",
                length=4800,
                climb=120,
                controls=["101", "102"],
            ),
            CourseType(
                id=2,
                event_id=1,
                name="Bahn B",
                length=None,
                climb=None,
                controls=["104"],
            ),
        ],
        [
            ClassInfoType(
                id=1,
                name="Elite Men",
                short_name=None,
                course_id=2,
                course_name="Bahn B",
                course_length=None,
                course_climb=None,
                number_of_controls=None,
                params=ClassParams(),
            ),
            ClassInfoType(
                id=2,
                name="Elite Woman",
                short_name=None,
                course_id=1,
                course_name="Bahn A",
                course_length=None,
                course_climb=None,
                number_of_controls=None,
                params=ClassParams(),
            ),
            ClassInfoType(
                id=3,
                name="Beginners",
                short_name=None,
                course_id=None,
                course_name=None,
                course_length=None,
                course_climb=None,
                number_of_controls=None,
                params=ClassParams(),
            ),
        ],
    )
    t2 = datetime.now()
    check_document(document=document, content=content, t1=t1, t2=t2)
