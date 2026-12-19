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


import csv
import io
from datetime import datetime
from datetime import timedelta

from unidecode import unidecode

from ooresults.imports.types.entry_dict import EntryDict
from ooresults.otypes import result_type
from ooresults.otypes import start_type
from ooresults.otypes.class_type import ClassInfoType
from ooresults.otypes.competitor_type import Sex
from ooresults.otypes.entry_type import EntryType
from ooresults.otypes.result_type import ResultStatus
from ooresults.otypes.result_type import SpStatus


def cp1252(value: str) -> str:
    try:
        _ = value.encode("windows-1252")
        return value
    except Exception:
        return unidecode(value)


def create(entries: list[EntryType], class_list: list[ClassInfoType]) -> bytes:
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";", quoting=csv.QUOTE_MINIMAL)

    # write header
    writer.writerow(
        [
            "Stnr",
            "Chip",
            "Datenbank Id",
            "Nachname",
            "Vorname",
            "Jg",
            "G",
            "Block",
            "AK",
            "Start",
            "Ziel",
            "Zeit",
            "Wertung",
            "Club-Nr.",
            "Abk",
            "Ort",
            "Nat",
            "Katnr",
            "Kurz",
            "Lang",
        ]
    )

    STATUS_MAP = {
        ResultStatus.INACTIVE: "",
        ResultStatus.ACTIVE: "",
        ResultStatus.FINISHED: "",
        ResultStatus.OK: "0",
        ResultStatus.MISSING_PUNCH: "3",
        ResultStatus.DID_NOT_START: "1",
        ResultStatus.DID_NOT_FINISH: "2",
        ResultStatus.OVER_TIME: "5",
        ResultStatus.DISQUALIFIED: "4",
    }

    # write entries
    for i, e in enumerate(entries):
        class_no = ""
        class_name = ""
        class_short_name = ""
        for j, c in enumerate(class_list):
            if c.id == e.class_id:
                class_no = str(j + 1)
                class_name = c.name
                if c.short_name:
                    class_short_name = c.short_name
                else:
                    class_short_name = class_name
                break

        # export only items with defined name
        if e.last_name:
            last_name = e.last_name
            first_name = e.first_name if e.first_name is not None else ""
            chip = e.chip if e.chip is not None else ""

            year = str(e.year) if e.year is not None else ""

            sex = {None: "", Sex.FEMALE: "W", Sex.MALE: "M"}[e.sex]
            not_competing = "X" if e.not_competing else "0"

            start_time = ""
            if e.result.start_time is not None:
                start_time = e.result.start_time.strftime("%H:%M:%S")

            finish_time = ""
            if e.result.finish_time is not None:
                finish_time = e.result.finish_time.strftime("%H:%M:%S")

            result_time = ""
            if e.result.time is not None:
                h = e.result.time // 3600
                m = e.result.time % 3600 // 60
                s = e.result.time % 60
                result_time = f"{h}:{m:02d}:{s:02d}"

            status = STATUS_MAP.get(e.result.status, "")

            club_id = str(e.club_id) if e.club_id is not None else ""
            club_name = ""
            if e.club_id is not None and e.club_name is not None:
                club_name = e.club_name

            writer.writerow(
                [
                    str(i + 1),  # Stnr
                    chip,  # Chip
                    "",  # Datenbank Id
                    cp1252(last_name),  # Nachname
                    cp1252(first_name),  # Vorname
                    year,  # Jg
                    sex,  # G
                    "",  # Block
                    not_competing,  # AK
                    start_time,  # Start
                    finish_time,  # Ziel
                    result_time,  # Zeit
                    status,  # Wertung
                    club_id,  # Club-Nr.
                    "",  # Abk
                    cp1252(club_name),  # Ort
                    "",  # Nat
                    class_no,  # Katnr
                    class_short_name,  # Kurz
                    class_name,  # Lang
                ]
            )

    content = output.getvalue()
    output.close()
    return content.encode(encoding="windows-1252")


def _detect_dialect(sample: str, delimiters: str) -> csv.Dialect | type[csv.Dialect]:
    # Optional: clevercsv for better dialect detection
    try:
        import clevercsv  # type: ignore[import-not-found]  # noqa: PLC0415

        d = clevercsv.Sniffer().sniff(sample=sample, delimiters=delimiters)
        if d is not None:
            return d.to_csv_dialect()
        pass
    except Exception:
        pass

    # Standard library csv.Sniffer
    try:
        d = csv.Sniffer().sniff(sample=sample, delimiters=delimiters)
        if d is not None:
            return d
    except Exception:
        pass

    # Fallback: use delimiter of the first line (header line)
    try:
        first_line = sample.splitlines()[0]
        d = csv.Sniffer().sniff(sample=first_line, delimiters=delimiters)
        if d is not None:
            return d
    except Exception:
        pass

    raise RuntimeError("Delimiter not recognized")


def parse(content: bytes) -> list[EntryDict]:
    column_nr: dict[str, int] = {}
    parsed_result: list[EntryDict] = []

    try:
        decoded_content = content.decode(encoding="utf-8")
    except Exception:
        decoded_content = content.decode(encoding="windows-1252")

    dialect = _detect_dialect(sample=decoded_content, delimiters=",;\t")
    for values in csv.reader(io.StringIO(decoded_content), dialect=dialect):
        if column_nr == {}:
            for i, v in enumerate(values):
                if v in ["Chip", "Chipno", "Chipnr", "SI card1"]:
                    column_nr["chip"] = i
                    break
            else:
                raise RuntimeError("Chip column not found")

            for i, v in enumerate(values):
                if v in ["First name", "Vorname"]:
                    column_nr["first_name"] = i
                    break
            else:
                raise RuntimeError("First name column not found")

            for i, v in enumerate(values):
                if v in ["Last name", "Nachname", "Surname"]:
                    column_nr["last_name"] = i
                    break
            else:
                raise RuntimeError("Last name column not found")

            for i, v in enumerate(values):
                if v in ["Time", "Zeit", "Time1"]:
                    column_nr["time"] = i
                    break
            else:
                raise RuntimeError("Time column not found")

            for i, v in enumerate(values):
                if v in ["Gender", "G", "S"]:
                    column_nr["sex"] = i
                    break
            else:
                raise RuntimeError("Sex column not found")

            for i, v in enumerate(values):
                if v in ["Year", "Jg", "YB"]:
                    column_nr["year"] = i
                    break
            else:
                raise RuntimeError("Year column not found")

            for i, v in enumerate(values):
                if v in ["AK", "nc"]:
                    column_nr["AK"] = i
                    break
            else:
                raise RuntimeError("AK column not found")

            for i, v in enumerate(values):
                if v in ["Result", "Wertung", "Classifier", "Classifier1"]:
                    column_nr["status"] = i
                    break
            else:
                raise RuntimeError("Result column not found")

            for i, v in enumerate(values):
                if v in ["Class", "Lang", "Long"]:
                    column_nr["class_"] = i
                    break
            else:
                raise RuntimeError("Class column not found")

            for i, v in enumerate(values):
                if v in ["City", "Ort"]:
                    column_nr["club"] = i
                    break
            else:
                raise RuntimeError("City column not found")

            for i, v in enumerate(values):
                if v in ["Cl.name", "Abk"]:
                    column_nr["club1"] = i
                    break
            else:
                raise RuntimeError("Cl.name column not found")

            for i, v in enumerate(values):
                if v in ["Start", "Start1"]:
                    column_nr["start_time"] = i
                    break
            else:
                raise RuntimeError("Start column not found")

            for i, v in enumerate(values):
                if v in ["Ziel", "Finish", "Finish1"]:
                    column_nr["finish_time"] = i
                    break
            else:
                raise RuntimeError("Finish column not found")

            for i, v in enumerate(values):
                if v in ["Text1"]:
                    column_nr["text_1"] = i
                    break

            for i, v in enumerate(values):
                if v in ["Text2"]:
                    column_nr["text_2"] = i
                    break

            for i, v in enumerate(values):
                if v in ["Text3"]:
                    column_nr["text_3"] = i
                    break

            for i, v in enumerate(values):
                if v in ["Posten1", "Control1"]:
                    column_nr["split_time"] = i
                    break
        else:
            r: EntryDict = {}
            start = start_type.PersonRaceStart()
            result = result_type.PersonRaceResult()
            fields: dict[int, str] = {}
            club1 = ""

            for column, nr in column_nr.items():
                item = values[nr].strip()
                if column == "status":
                    mapping = {
                        "0": ResultStatus.OK,
                        "1": ResultStatus.DID_NOT_START,
                        "2": ResultStatus.DID_NOT_FINISH,
                        "3": ResultStatus.MISSING_PUNCH,
                        "4": ResultStatus.DISQUALIFIED,
                        "5": ResultStatus.OVER_TIME,
                    }
                    result.status = mapping.get(item, ResultStatus.INACTIVE)
                elif column == "start_time":
                    if item != "":
                        t = 0
                        for i in item.split(":"):
                            t = 60 * t + int(i)
                        d = datetime(year=1900, month=1, day=1) + timedelta(seconds=t)
                        start.start_time = d
                elif column == "finish_time":
                    if item != "":
                        t = 0
                        for i in item.split(":"):
                            t = 60 * t + int(i)
                        d = datetime(year=1900, month=1, day=1) + timedelta(seconds=t)
                        result.finish_time = d
                        result.punched_finish_time = d
                elif column == "time":
                    try:
                        t = 0
                        for i in item.split(":"):
                            t = 60 * t + int(i)
                        result.time = t
                    except Exception:
                        pass
                elif column == "first_name":
                    r["first_name"] = item
                elif column == "last_name":
                    r["last_name"] = item
                elif column == "class_":
                    r["class_"] = item
                elif column == "chip":
                    r["chip"] = item
                elif column == "club":
                    r["club"] = item
                elif column == "club1":
                    club1 = item
                elif column == "year":
                    try:
                        if int(item) <= 25:
                            r["year"] = 2000 + int(item)
                        elif int(item) <= 99:
                            r["year"] = 1900 + int(item)
                        else:
                            r["year"] = int(item)
                    except Exception:
                        r["year"] = None
                elif column == "sex":
                    if item == "":
                        r["sex"] = None
                    elif item in ["f", "F", "w", "W", "d", "D"]:
                        r["sex"] = Sex.FEMALE
                    else:
                        r["sex"] = Sex.MALE
                elif column == "AK":
                    r["not_competing"] = item == "X"
                elif column == "text_1":
                    fields[0] = item
                elif column == "text_2":
                    fields[1] = item
                elif column == "text_3":
                    fields[2] = item
                elif column == "split_time":
                    for i in range(column_nr[column], len(values) - 1, 2):
                        # posten_1, stempelzeit_1, ..., posten_n, stempelzeit_n
                        control_code = values[i]
                        control_time = values[i + 1]
                        try:
                            t = 0
                            for j in control_time.split(":"):
                                t = 60 * t + int(j)
                        except Exception:
                            t = None

                        punch_time = None
                        if start.start_time and t is not None:
                            punch_time = start.start_time + timedelta(seconds=t)

                        status = SpStatus.MISSING if control_time == "-----" else None
                        result.split_times.append(
                            result_type.SplitTime(
                                punch_time=punch_time,
                                control_code=control_code,
                                time=t,
                                status=status,
                            )
                        )

            # add extra fields
            if fields:
                r["fields"] = fields

            # correct status
            if (
                result.time is None
                and result.finish_time is None
                and result.status == ResultStatus.OK
            ):
                result.status = ResultStatus.INACTIVE

            # SportSoftware use column "club", but OOnet use column "club1"
            # In contrast to SportSoftware, OOnet does not write any sex information
            if r["sex"] is None and club1 != "":
                r["club"] = club1

            # store start time as start punch time only if finish time is defined
            # or status is missing punch, did not finished or over time
            if result.finish_time is not None or result.status in [
                ResultStatus.MISSING_PUNCH,
                ResultStatus.DID_NOT_FINISH,
                ResultStatus.OVER_TIME,
            ]:
                result.start_time = start.start_time
                result.punched_start_time = start.start_time

            r["start"] = start
            r["result"] = result
            # do not import entries with special names
            blacklist = ("Vacant", "Vakant", "Reserve")
            if r["last_name"] not in blacklist or r["first_name"] != "":
                parsed_result.append(r)

    return parsed_result
