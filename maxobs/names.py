"""Working folder and names of events and states, as in PiTCT.

If PiTCT is installed, its own folder and names are used.  Then functions of both packages can be mixed freely.
"""
import warnings
from pathlib import Path

try:
    from pitct.config import Config
    from pitct.name_converter import NameConverter
    config = Config.get_instance()
except Exception:                                      # PiTCT is not installed: the same behavior without it
    class config:
        SAVE_FOLDER = Path.cwd()

    class NameConverter:
        event_encode_dict, state_encode_dict = {}, {}

        @classmethod
        def reset(cls):
            cls.event_encode_dict, cls.state_encode_dict = {}, {}

        @classmethod
        def event_encode(cls, event, is_uncontrollable=False, create=True):
            if isinstance(event, int):
                return event
            for number, name in cls.event_encode_dict.items():
                if name == event:
                    if create and is_uncontrollable != (number % 2 == 0):
                        raise RuntimeError("event %r is used as controllable and as uncontrollable" % event)
                    return number
            if not create:
                raise RuntimeError("Undefined Event: %s" % event)
            number = 0 if is_uncontrollable else 1
            while number in cls.event_encode_dict:
                number += 2
            cls.event_encode_dict[number] = event
            return number

        @classmethod
        def event_decode(cls, event, convert=True):
            return cls.event_encode_dict.get(event, event) if convert else event

        @classmethod
        def state_encode(cls, name, state, create=True):
            if isinstance(state, int):
                return state
            table = cls.state_encode_dict.setdefault(name, {})
            for number, s in table.items():
                if s == state:
                    return number
            if not create:
                raise RuntimeError("Undefined State: %s" % state)
            table[len(table)] = state
            return len(table) - 1

        @classmethod
        def state_decode(cls, name, state, convert=True):
            return cls.state_encode_dict.get(name, {}).get(state, state) if convert else state

        @classmethod
        def encode_all(cls, name, trans_list):
            cls.state_encode_dict[name] = {}
            types = {(type(s), type(e), type(t)) for s, e, t, *_ in trans_list}
            if len(types) > 1:
                raise RuntimeError("string and integer names cannot be mixed")
            encoded = []
            for s, e, t, *kind in trans_list:
                if isinstance(e, str) and not kind:
                    warnings.warn("'c' or 'u' is not specified for event %s; it is set to be controllable" % e)
                elif isinstance(e, str) and kind not in (["c"], ["u"]):
                    raise RuntimeError("Unknown argument. Select 'u' or 'c'")
                s = cls.state_encode(name, s)
                e = cls.event_encode(e, kind == ["u"])
                encoded.append((s, e, cls.state_encode(name, t)))
            return encoded
