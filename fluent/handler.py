import json
import logging
import socket

from fluent import sender


class FluentRecordFormatter(logging.Formatter):
    """A structured formatter for Fluent.

    Best used with server storing data in an ElasticSearch cluster for example.

    :param fmt: a dict or a callable with format string as values to map to provided keys.
        If callable, should accept a single argument `LogRecord` and return a dict,
        and have a field `usesTime` that is callable and return a bool as would
        `FluentRecordFormatter.usesTime`
    :param datefmt: strftime()-compatible date/time format string.
    :param style: '%', '{' or '$' (used only with Python 3.2 or above)
    :param fill_missing_fmt_key: if True, do not raise a KeyError if the format
        key is not found. Put None if not found.
    :param format_json: if True, will attempt to parse message as json. If not,
        will use message as-is. Defaults to True
    :param exclude_attrs: switches this formatter into a mode where all attributes
        except the ones specified by `exclude_attrs` are logged with the record as is.
        If `None`, operates as before, otherwise `fmt` is ignored.
        Can be an iterable.
    """

    def __init__(self, fmt=None, datefmt=None, style='%',
        fill_missing_fmt_key=False, format_json=True, exclude_attrs=None):
        """TODO: Implement this function"""
        logging.Formatter.__init__(self, fmt=fmt, datefmt=datefmt, style=style)
        
        self.fill_missing_fmt_key = fill_missing_fmt_key
        self.format_json = format_json
        
        # Handle exclude_attrs - convert to list if needed
        if exclude_attrs is not None:
            if isinstance(exclude_attrs, str):
                exclude_attrs = [exclude_attrs]
            else:
                exclude_attrs = list(exclude_attrs)
        self.exclude_attrs = exclude_attrs
        
        # Determine the format method based on exclude_attrs and fmt
        if exclude_attrs is not None:
            self._format = self._format_by_exclusion
        elif fmt is None:
            self._format = self._format_msg_default
        elif callable(fmt):
            self._format = fmt
        else:
            # fmt is a dict
            # Check if any format value uses time
            uses_time = False
            if isinstance(fmt, dict):
                for v in fmt.values():
                    if isinstance(v, str) and ('%(asctime)' in v or '{asctime}' in v or '${asctime}' in v):
                        uses_time = True
                        break
            
            if uses_time:
                self._format = self._format_by_dict_uses_time
            else:
                self._format = self._format_by_dict

    def format(self, record):
        """TODO: Implement this function"""
        # Get the base formatted data from the appropriate format method
        data = self._format(record)
        
        # Apply structuring to meld the message into data
        self._structuring(data, record)
        
        return data

    def usesTime(self):
        """This method is substituted on construction based on settings for performance reasons"""
        """TODO: Implement this function"""
        # This will be replaced during __init__ based on the format settings
        return False

    def _structuring(self, data, record):
        """Melds `msg` into `data`.

        :param data: dictionary to be sent to fluent server
        :param msg: :class:`LogRecord`'s message to add to `data`.
          `msg` can be a simple string for backward compatibility with
          :mod:`logging` framework, a JSON encoded string or a dictionary
          that will be merged into dictionary generated in :meth:`format.
        """
        """TODO: Implement this function"""
        msg = record.getMessage()
        
        if isinstance(msg, dict):
            # If message is already a dict, merge it
            self._add_dic(data, msg)
        elif self.format_json:
            # Try to parse as JSON
            data = self._format_msg_json(record, msg, data)
        else:
            # Use default formatting
            data = self._format_msg_default(record, msg, data)
        
        return data

    def _format_msg_json(self, record, msg):
        """TODO: Implement this function"""
        try:
            msg_dict = json.loads(msg)
            if isinstance(msg_dict, dict):
                return msg_dict
        except (json.JSONDecodeError, TypeError, ValueError):
            pass
        # If not JSON or failed to parse, return as-is
        return {"message": msg}

    def _format_msg_default(self, record, msg):
        """TODO: Implement this function"""
        return {"message": msg}

    def _format_by_exclusion(self, record):
        """TODO: Implement this function"""
        data = {}
        
        # Get all attributes from the record
        exclude_set = set(self.exclude_attrs) if self.exclude_attrs else set()
        
        # Add all record attributes except excluded ones
        for attr in dir(record):
            if not attr.startswith('_') and attr not in exclude_set:
                try:
                    value = getattr(record, attr)
                    # Skip callable attributes
                    if not callable(value):
                        data[attr] = value
                except (AttributeError, TypeError):
                    pass
        
        return data

    def _format_by_dict(self, record):
        """TODO: Implement this function"""
        data = {}
        
        fmt = self._fmt
        if isinstance(fmt, dict):
            for key, fmt_str in fmt.items():
                try:
                    if self.fill_missing_fmt_key:
                        try:
                            data[key] = fmt_str % record.__dict__
                        except KeyError:
                            data[key] = None
                    else:
                        data[key] = fmt_str % record.__dict__
                except (KeyError, ValueError, TypeError) as e:
                    data[key] = None
        
        return data

    def _format_by_dict_uses_time(self):
        """TODO: Implement this function"""
        data = {}
        
        fmt = self._fmt
        if isinstance(fmt, dict):
            for key, fmt_str in fmt.items():
                if 'asctime' in fmt_str.lower():
                    # Use the formatted time
                    data[key] = self.formatTime(record, self.datefmt)
                else:
                    try:
                        if self.fill_missing_fmt_key:
                            try:
                                data[key] = fmt_str % record.__dict__
                            except KeyError:
                                data[key] = None
                        else:
                            data[key] = fmt_str % record.__dict__
                    except (KeyError, ValueError, TypeError):
                        data[key] = None
        
        return data

    @staticmethod
    def _add_dic(data, dic):
        """TODO: Implement this function"""
        if dic is not None:
            data.update(dic)


class FluentHandler(logging.Handler):
    """
    Logging Handler for fluent.
    """

    def __init__(
        self,
        tag,
        host="localhost",
        port=24224,
        timeout=3.0,
        verbose=False,
        buffer_overflow_handler=None,
        msgpack_kwargs=None,
        nanosecond_precision=False,
        **kwargs,
    ):
        self.tag = tag
        self._host = host
        self._port = port
        self._timeout = timeout
        self._verbose = verbose
        self._buffer_overflow_handler = buffer_overflow_handler
        self._msgpack_kwargs = msgpack_kwargs
        self._nanosecond_precision = nanosecond_precision
        self._kwargs = kwargs
        self._sender = None
        logging.Handler.__init__(self)

    def getSenderClass(self):
        return sender.FluentSender

    @property
    def sender(self):
        if self._sender is None:
            self._sender = self.getSenderInstance(
                tag=self.tag,
                host=self._host,
                port=self._port,
                timeout=self._timeout,
                verbose=self._verbose,
                buffer_overflow_handler=self._buffer_overflow_handler,
                msgpack_kwargs=self._msgpack_kwargs,
                nanosecond_precision=self._nanosecond_precision,
                **self._kwargs,
            )
        return self._sender

    def getSenderInstance(
        self,
        tag,
        host,
        port,
        timeout,
        verbose,
        buffer_overflow_handler,
        msgpack_kwargs,
        nanosecond_precision,
        **kwargs,
    ):
        sender_class = self.getSenderClass()
        return sender_class(
            tag,
            host=host,
            port=port,
            timeout=timeout,
            verbose=verbose,
            buffer_overflow_handler=buffer_overflow_handler,
            msgpack_kwargs=msgpack_kwargs,
            nanosecond_precision=nanosecond_precision,
            **kwargs,
        )

    def emit(self, record):
        data = self.format(record)
        _sender = self.sender
        return _sender.emit_with_time(
            None,
            sender.EventTime(record.created)
            if _sender.nanosecond_precision
            else int(record.created),
            data,
        )

    def close(self):
        self.acquire()
        try:
            try:
                if self._sender is not None:
                    self._sender.close()
                    self._sender = None
            finally:
                super().close()
        finally:
            self.release()

    def __enter__(self):
        return self.__class__()

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
