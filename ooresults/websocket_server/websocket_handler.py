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


import asyncio
import bz2
import copy
import dataclasses
import datetime
import functools
import json
import logging
import time
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from typing import Optional
from typing import ParamSpec
from typing import TypeVar

import tzlocal
import websockets.exceptions
from websockets.asyncio.server import ServerConnection
from websockets.frames import CloseCode

from ooresults import model
from ooresults.imports.iof import iof_result_list
from ooresults.imports.iof.iof_result_list import ResultListStatus
from ooresults.otypes import result_type
from ooresults.otypes.event_type import EventType
from ooresults.otypes.result_type import ResultStatus
from ooresults.otypes.result_type import SpStatus
from ooresults.repo.repo import EventNotFoundError
from ooresults.utils import render
from ooresults.websocket_server import streaming_status
from ooresults.websocket_server.credentials import credentials


class FileTooLargeError(Exception):
    pass


class MessageError(Exception):
    def __init__(self, code: CloseCode, reason: str = "") -> None:
        super().__init__()
        self.code = code
        self.reason = reason


@dataclasses.dataclass
class ConnectionParameter:
    event_id: Optional[int] = None
    show_result: bool = False


_P = ParamSpec("_P")
_R = TypeVar("_R")


class WebSocketHandler:
    def __init__(self, demo_reader: bool = False, import_stream: bool = False):
        self.demo_reader = demo_reader
        self.import_stream = import_stream
        self.connections: dict[ServerConnection, ConnectionParameter] = {}
        self.messages: defaultdict[int, list[dict]] = defaultdict(list)
        self.cardreader_status: dict[int, str] = {}
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.update_result = asyncio.Event()
        streaming_status.status.register(callback=self.update_event)

        #
        # Cardreader status:
        #
        # readerOffline
        # readerDisconnected
        # readerConnected
        # cardInserted
        # cardRemoved
        # cardRead
        # result
        #

    async def to_thread(
        self, func: Callable[_P, _R], /, *args: _P.args, **kwargs: _P.kwargs
    ) -> _R:
        """Replace asyncio.to_thread and use a ThreadPoolExecutor(2) instance."""
        loop: asyncio.AbstractEventLoop = asyncio.get_running_loop()
        func_call: Callable[[], _R] = functools.partial(func, *args, **kwargs)
        return await loop.run_in_executor(self.executor, func_call)

    async def send_new_result(self) -> None:
        while True:
            try:
                await asyncio.wait_for(self.update_result.wait(), timeout=60)
                self.update_result.clear()
            except asyncio.TimeoutError:
                pass

            try:
                d: defaultdict[int, list[ServerConnection]] = defaultdict(list)
                for conn, v in self.connections.items():
                    if v.event_id is not None and v.show_result:
                        d[v.event_id].append(conn)

                for event_id, connections in d.items():
                    try:
                        event, class_results = await asyncio.to_thread(
                            model.results.event_class_results, event_id=event_id
                        )

                        # display only finished entries
                        finished_class_results = []
                        for class_, ranked_results in class_results:
                            results = [
                                r
                                for r in ranked_results
                                if r.entry.result.status
                                not in (
                                    ResultStatus.INACTIVE,
                                    ResultStatus.ACTIVE,
                                    ResultStatus.DID_NOT_START,
                                )
                            ]
                            finished_class_results.append((class_, results))

                        html_code = render.si1_results(
                            event=event, class_results=finished_class_results
                        )
                        data = json.dumps({"status": "result", "data": html_code})

                        for conn in connections:
                            try:
                                await conn.send(data)
                            except websockets.exceptions.ConnectionClosed:
                                pass
                    except EventNotFoundError:
                        pass

            except asyncio.CancelledError:
                raise
            except Exception as e:
                logging.exception(e)

    async def update_event(self, event: EventType) -> None:
        for conn, value in list(self.connections.items()):
            if event.id == value.event_id:
                await self.send(conn=conn, event=copy.deepcopy(event), message={})

    async def send_to_all(self, event: EventType, message: dict) -> None:
        for conn, value in list(self.connections.items()):
            if event.id == value.event_id:
                await self.send(conn=conn, event=copy.deepcopy(event), message=message)

    async def send(
        self, conn: ServerConnection, event: EventType, message: dict
    ) -> None:
        status = self.cardreader_status.get(event.id, "readerOffline")

        if conn.request and conn.request.path == "/si2":
            stream_status = streaming_status.status.get(id=event.id)
            print("stream_status:", stream_status)
            data = render.reader_table(
                status=status,
                stream_status=stream_status,
                event=event,
                messages=self.messages.get(event.id, []),
            )
        else:
            if status != "cardRead":
                data = message.get("controlCard", "")
            elif message.get("error", None) is not None:
                data = render.si1_error(message=message)
            elif message.get("lastName", None) is not None:
                data = render.si1_data(message=message)
            else:
                data = ""
                # Cardreader status cardRead does not switch back to
                # readerConnected. Send readerConnected if no data exist.
                if status == "cardRead":
                    status = "readerConnected"

            data = json.dumps(
                {
                    "status": status,
                    "name": event.name,
                    "date": event.date.isoformat(),
                    "data": str(data),
                }
            )
        try:
            await conn.send(str(data))
        except websockets.exceptions.ConnectionClosed:
            pass

    def process_import_message(self, event_key: str, message: bytes) -> None:
        """Import an IOF 3.0 result list (optionally bz2 compressed).

        1. Find the event corresponding to given event_key.
           If no such event is found, an ooresults.repo.EventNotFoundError is raised.
        2. The message can be bz2 compressed or uncompressed.
           If the decompressed data is larger than 10 MB a FileToLargeError is raised.
        3. Parse the IOF result list.
        4. Import entries.
        """
        event = model.events.get_event_by_event_key(event_key=event_key)

        try:
            decompressor = bz2.BZ2Decompressor()
            data = decompressor.decompress(data=message, max_length=10_000_000)
            if not decompressor.eof:
                raise FileTooLargeError("Decompressed result list is larger than 10 MB")
        except OSError:
            data = message

        _, entries, status = iof_result_list.parse_result_list(content=data)
        model.entries.import_entries(
            event_id=event.id,
            entries=entries,
            event_key=event_key,
            clear_entries=status != ResultListStatus.DELTA,
        )
        model.entries.cached_result.clear_cache(event_id=event.id)

    def process_cardreader_message(
        self, message: bytes, event_key: str
    ) -> tuple[str, EventType, dict[str, Any]]:
        event = model.events.get_event_by_event_key(event_key=event_key)

        decompressor = bz2.BZ2Decompressor()
        try:
            d = decompressor.decompress(data=message, max_length=100_000)
            data = d.decode()
        except OSError:
            raise RuntimeError("Data not bz2 compressed")
        except UnicodeDecodeError:
            raise RuntimeError("Data not utf-8 encoded")
        if not decompressor.eof:
            raise RuntimeError("Data too large")

        try:
            item = json.loads(data)
        except Exception:
            raise RuntimeError("Data not json deserialisable")

        try:
            item = model.results.parse_cardreader_log(item=item)
        except Exception as e:
            raise RuntimeError(str(e))

        try:
            return model.results.store_cardreader_result(
                event_id=event.id,
                event_key=event.key,
                item=item,
            )
        except EventNotFoundError as e:
            raise RuntimeError(str(e))

    async def handler(self, websocket: ServerConnection) -> None:
        if websocket.request is None:
            await websocket.close(code=CloseCode.ABNORMAL_CLOSURE)
            return

        addr = f"addr: {websocket.remote_address}, path: {websocket.request.path}"
        logging.info(f"WebSocket connected, {addr}")

        if websocket.request.path == "/import":
            event_key = websocket.request.headers.get("X-Event-Key", "")
            try:
                if self.import_stream:
                    async for message in websocket:
                        t1 = time.time()
                        if isinstance(message, str):
                            raise MessageError(code=CloseCode.INVALID_DATA)
                        await asyncio.to_thread(
                            self.process_import_message,
                            event_key=event_key,
                            message=message,
                        )
                        await websocket.send(json.dumps({"result": "ok"}))
                        t2 = time.time()
                        logging.info(
                            f"Importing result, {websocket.remote_address[0]}, {len(message)}, {t2 - t1:.3f}"
                        )

            except websockets.exceptions.ConnectionClosed:
                pass
            except EventNotFoundError:
                await websocket.send(json.dumps({"result": "eventNotFound"}))
            except FileTooLargeError:
                await websocket.send(json.dumps({"result": "fileTooLarge"}))
            except Exception as e:
                logging.exception(e)
                await websocket.send(json.dumps({"result": "error"}))
            finally:
                await websocket.close()
                logging.info(f"WebSocket closed, {addr}")

        elif websocket.request.path == "/demo" and self.demo_reader:
            event: Optional[EventType] = None
            try:
                async for message in websocket:
                    # workaround to detect lost websocket connection in the browser
                    # see https://stackoverflow.com/questions/26971026/handling-connection-loss-with-websockets
                    if message == "__ping__":
                        await websocket.send("__pong__")
                    else:
                        print("WEBSOCKET RECEIVED", websocket, message)

                        item = json.loads(message)
                        #
                        # item = {
                        #     'key': '4711',
                        #     'code': ['Check', 'Start', '', '', '', '', '', '', '', '', 'Finish'],
                        #     'time': ['10:11:12', '', '', '', '', '', '', '', '', '', '10:23:23'],
                        #     'card': '1111',
                        # }
                        #

                        d = result_type.CardReaderMessage(
                            entry_type="cardRead",
                            entry_time=datetime.datetime.now(),
                            control_card=item.get("card", None),
                            result=None,
                        )

                        # find event and add the event date to the times entered
                        # on the webpage
                        event_key = item["key"]
                        act_event = await asyncio.to_thread(
                            model.events.get_event_by_event_key, event_key=event_key
                        )

                        def parse_time(value: str) -> datetime.datetime:
                            return datetime.datetime.combine(
                                date=act_event.date,
                                time=datetime.datetime.strptime(
                                    value, "%H:%M:%S"
                                ).time(),
                                tzinfo=tzlocal.get_localzone(),
                            )

                        result = result_type.PersonRaceResult(
                            status=ResultStatus.FINISHED
                        )
                        _code = item["code"]
                        _time = item["time"]
                        if _code[0] == "Check" and _time[0] != "":
                            result.punched_check_time = parse_time(_time[0])
                        if _code[1] == "Start" and _time[1] != "":
                            result.punched_start_time = parse_time(_time[1])
                            result.si_punched_start_time = parse_time(_time[1])
                        if _code[-1] == "Finish" and _time[-1] != "":
                            result.punched_finish_time = parse_time(_time[-1])
                            result.si_punched_finish_time = parse_time(_time[-1])

                        result.start_time = result.punched_start_time
                        result.finish_time = result.punched_finish_time
                        for i in range(2, 10):
                            if _code[i] != "" and _time[i] != "":
                                result.split_times.append(
                                    result_type.SplitTime(
                                        control_code=_code[i],
                                        punch_time=parse_time(_time[i]),
                                        si_punch_time=parse_time(_time[i]),
                                        status=SpStatus.ADDITIONAL,
                                    )
                                )
                        d.result = result

                        try:
                            xxx = await asyncio.to_thread(
                                model.results.store_cardreader_result,
                                event_id=act_event.id,
                                event_key=item["key"],
                                item=d,
                            )
                            status, event, res = xxx
                        except EventNotFoundError as e:
                            raise RuntimeError(str(e))

                        self.cardreader_status[event.id] = status

                        if "entryTime" in res:
                            res["entryTime"] = res["entryTime"].strftime("%H:%M:%S")

                        if status == "cardRead":
                            self.messages[event.id].append(res.copy())
                        await self.send_to_all(
                            event=copy.deepcopy(event), message=res.copy()
                        )

                        res["readerStatus"] = status
                        res["event"] = event.name
                        if "status" in res:
                            res["status"] = res["status"].name
                        print(res)

                        if status == "cardRead":
                            self.update_result.set()

            except websockets.exceptions.ConnectionClosed:
                pass
            except Exception as e:
                logging.exception(e)
                await websocket.close()
            finally:
                logging.info(f"WebSocket closed, {addr}")
                if event:
                    if event.id in self.cardreader_status:
                        del self.cardreader_status[event.id]
                    await self.send_to_all(event=copy.deepcopy(event), message={})

        elif websocket.request.path == "/cardreader":
            event = None
            event_key = websocket.request.headers.get("X-Event-Key", "")
            try:
                print(f">>>>>> cardreader, key: {event_key}, {addr}")
                async for message in websocket:
                    if isinstance(message, str):
                        raise MessageError(code=CloseCode.INVALID_DATA)

                    xxx = await asyncio.to_thread(
                        self.process_cardreader_message,
                        message=message,
                        event_key=event_key,
                    )
                    status, event, res = xxx
                    self.cardreader_status[event.id] = status

                    if "entryTime" in res:
                        res["entryTime"] = res["entryTime"].strftime("%H:%M:%S")

                    if status == "cardRead":
                        self.messages[event.id].append(res.copy())
                    await self.send_to_all(
                        event=copy.deepcopy(event), message=res.copy()
                    )

                    res["readerStatus"] = status
                    res["event"] = event.name
                    if "status" in res:
                        res["status"] = res["status"].name
                    print(res)
                    await websocket.send(json.dumps(res))

                    if status == "cardRead":
                        self.update_result.set()

            except websockets.exceptions.ConnectionClosed:
                pass
            except Exception as e:
                logging.exception(e)
                await websocket.send(str(e))
                await websocket.close()
            finally:
                logging.info(f"WebSocket closed, {addr}")
                if event:
                    if event.id in self.cardreader_status:
                        del self.cardreader_status[event.id]
                    await self.send_to_all(event=copy.deepcopy(event), message={})

        elif websocket.request.path in ("/si1", "/si2"):

            async def _timeout_auth() -> None:
                try:
                    await asyncio.sleep(5)
                    await websocket.close(
                        code=CloseCode.INTERNAL_ERROR, reason="__unauthorized___"
                    )
                except asyncio.CancelledError:
                    pass

            close_code = CloseCode.NORMAL_CLOSURE
            close_reason = ""
            timeout_auth = asyncio.create_task(coro=_timeout_auth())
            try:
                authorized = False
                async for value in websocket:
                    # workaround to detect lost websocket connection in the browser
                    # see https://stackoverflow.com/questions/26971026/handling-connection-loss-with-websockets
                    if value == "__ping__":
                        await websocket.send("__pong__")
                    else:
                        logging.info(f"Websocket received, {addr}, {str(value)}")
                        message = json.loads(value)

                        if "token" in message:
                            timeout_auth.cancel()
                            if credentials.check_token(token=message["token"]):
                                authorized = True
                            else:
                                raise MessageError(
                                    code=CloseCode.INTERNAL_ERROR,
                                    reason="__unauthorized___",
                                )

                        elif not authorized:
                            raise MessageError(
                                code=CloseCode.INTERNAL_ERROR,
                                reason="__unauthorized___",
                            )

                        elif websocket.request.path == "/si1" and "event_id" in message:
                            self.connections[websocket] = ConnectionParameter()
                            event_id = message["event_id"]
                            results = message["view"] == 0
                            self.connections[websocket].event_id = event_id
                            self.connections[websocket].show_result = results

                            try:
                                event = await asyncio.to_thread(
                                    model.events.get_event, id=event_id
                                )
                            except EventNotFoundError:
                                event = None

                            if event:
                                await self.send(conn=websocket, event=event, message={})
                                self.update_result.set()
                            else:
                                await websocket.send(
                                    json.dumps({"status": "readerOffline", "data": ""})
                                )

                        elif websocket.request.path == "/si2" and "event_id" in message:
                            self.connections[websocket] = ConnectionParameter()
                            event_id = int(message["event_id"])
                            self.connections[websocket].event_id = event_id

                            try:
                                event = await asyncio.to_thread(
                                    model.events.get_event, id=event_id
                                )
                                await self.send(conn=websocket, event=event, message={})
                            except EventNotFoundError:
                                pass

                        else:
                            raise MessageError(
                                code=CloseCode.INVALID_DATA,
                            )

            except websockets.exceptions.ConnectionClosed:
                pass
            except json.JSONDecodeError:
                close_code = CloseCode.INVALID_DATA
            except KeyError:
                close_code = CloseCode.INVALID_DATA
            except MessageError as e:
                close_code = e.code
                close_reason = e.reason
            finally:
                timeout_auth.cancel()
                if websocket in self.connections:
                    del self.connections[websocket]
                await websocket.close(code=close_code, reason=close_reason)
                logging.info(f"WebSocket closed, {addr}, {close_code}, {close_reason}")
