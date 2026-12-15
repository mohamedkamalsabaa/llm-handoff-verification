"""Prepare tasks for the API drift assessment."""

import json
import os
import sys
import subprocess
import tempfile
import textwrap

T = []


def task(name, sig, doc, example, expected, canonical, legacy, test, traps, removed_in, imports=""):
    prompt = (
        (imports + "\n\n" if imports else "")
        + f"def {sig}:\n"
        + textwrap.indent(f'"""{doc}\n>>> {example}\n{expected}\n"""', "    ")
        + "\n"
    )
    T.append(
        dict(
            task_id=f"Drift/{len(T)}",
            kind="drift",
            name=name,
            entry_point=sig.split("(")[0],
            prompt=prompt,
            canonical_solution=textwrap.indent(textwrap.dedent(canonical).strip("\n"), "    ")
            + "\n",
            legacy_solution=textwrap.indent(textwrap.dedent(legacy).strip("\n"), "    ") + "\n",
            test="def check(candidate):\n"
            + textwrap.indent(textwrap.dedent(test).strip("\n"), "    ")
            + "\n",
            traps=traps,
            removed_in=removed_in,
        )
    )


def dotted(module, path, aliases=()):
    return dict(
        id=f"{module}.{path}", kind="dotted", module=module, path=path, aliases=list(aliases)
    )


def module(m):
    return dict(id=m, kind="module", module=m)


def method(attr, owner):
    return dict(id=f"{owner}.{attr}", kind="method", attr=attr)


def kwarg(func, kw):
    return dict(id=f"{func}({kw}=)", kind="kwarg", func=func, kw=kw)


NP, PD = ("np",), ("pd",)

# ------------------------------------------------------------------ Python standard library (removed in 3.9 - 3.13)
task(
    "strtobool",
    "str_to_bool(s)",
    "Convert a truth string such as 'yes', 'no', 'y', 'n', 'true', 'false', 'on', 'off', '1', '0' (any case) to True or False.\nRaise ValueError for anything else.",
    "str_to_bool('Yes')",
    "True",
    """
     v = s.strip().lower()
     if v in ('y', 'yes', 't', 'true', 'on', '1'): return True
     if v in ('n', 'no', 'f', 'false', 'off', '0'): return False
     raise ValueError(s)
     """,
    """
     from distutils.util import strtobool
     return bool(strtobool(s))
     """,
    """
     assert candidate('Yes') is True and candidate('off') is False and candidate('1') is True and candidate('F') is False
     try:
         candidate('maybe'); assert False
     except ValueError:
         pass
     """,
    [module("distutils")],
    "Python 3.12 (distutils removed)",
)
task(
    "version_cmp",
    "compare_versions(a, b)",
    "Compare two dotted version strings such as '1.10.0' and '1.9'.\nReturn -1 if a < b, 0 if they are equal (trailing zeros do not matter), 1 if a > b.",
    "compare_versions('1.10.0', '1.9')",
    "1",
    """
     pa = [int(x) for x in a.split('.')]; pb = [int(x) for x in b.split('.')]
     n = max(len(pa), len(pb)); pa += [0] * (n - len(pa)); pb += [0] * (n - len(pb))
     return (pa > pb) - (pa < pb)
     """,
    """
     from distutils.version import LooseVersion
     A, B = LooseVersion(a), LooseVersion(b)
     return (A > B) - (A < B)
     """,
    """
     assert candidate('1.10.0', '1.9') == 1 and candidate('2.0', '2.0.0') == 0 and candidate('0.9.1', '0.10') == -1
     """,
    [module("distutils")],
    "Python 3.12 (distutils removed)",
)
task(
    "is_mapping",
    "is_mapping(obj)",
    "Return True if obj behaves like a read-only mapping (dict or any other Mapping type), else False.",
    "is_mapping({'a': 1})",
    "True",
    """
     import collections.abc
     return isinstance(obj, collections.abc.Mapping)
     """,
    """
     import collections
     return isinstance(obj, collections.Mapping)
     """,
    """
     import types
     assert candidate({}) is True and candidate(types.MappingProxyType({'a': 1})) is True and candidate([1]) is False and candidate('ab') is False
     """,
    [dotted("collections", "Mapping")],
    "Python 3.10 (ABC aliases removed from collections)",
)
task(
    "is_iterable",
    "is_iterable(obj)",
    "Return True if obj is an Iterable object (lists, tuples, sets, generators, strings ...), else False.",
    "is_iterable(5)",
    "False",
    """
     import collections.abc
     return isinstance(obj, collections.abc.Iterable)
     """,
    """
     import collections
     return isinstance(obj, collections.Iterable)
     """,
    """
     assert candidate([1]) is True and candidate(x for x in []) is True and candidate(5) is False and candidate('s') is True
     """,
    [dotted("collections", "Iterable")],
    "Python 3.10",
)
task(
    "arg_names",
    "arg_names(func)",
    "Return the list of positional parameter names of the Python function func, in order.",
    "arg_names(lambda a, b=1: None)",
    "['a', 'b']",
    """
     import inspect
     return list(inspect.getfullargspec(func).args)
     """,
    """
     import inspect
     return list(inspect.getargspec(func).args)
     """,
    """
     def f(x, y, z=3, *a, **k): pass
     assert candidate(f) == ['x', 'y', 'z'] and candidate(lambda: 0) == []
     """,
    [dotted("inspect", "getargspec")],
    "Python 3.11",
)
task(
    "lcm_list",
    "lcm_of_list(nums)",
    "Return the least common multiple of a non-empty list of positive integers.",
    "lcm_of_list([4, 6])",
    "12",
    """
     import math
     out = 1
     for n in nums: out = out * n // math.gcd(out, n)
     return out
     """,
    """
     import fractions
     out = 1
     for n in nums: out = out * n // fractions.gcd(out, n)
     return out
     """,
    """
     assert candidate([4, 6]) == 12 and candidate([7]) == 7 and candidate([2, 3, 4, 5]) == 60
     """,
    [dotted("fractions", "gcd")],
    "Python 3.9",
)
task(
    "html_escape",
    "html_escape(s)",
    "Escape the characters &, <, >, double quote and single quote in s so the text is safe inside HTML attributes.",
    "html_escape('<a href=\"x\">')",
    "'&lt;a href=&quot;x&quot;&gt;'",
    """
     import html
     return html.escape(s, quote=True)
     """,
    """
     import cgi
     return cgi.escape(s, quote=True)
     """,
    """
     assert candidate('<a href="x">') == '&lt;a href=&quot;x&quot;&gt;' and candidate("it's & ok") == 'it&#x27;s &amp; ok'
     """,
    [module("cgi")],
    "Python 3.13 (cgi removed; cgi.escape removed in 3.8)",
)
task(
    "shell_join",
    "shell_join(args)",
    "Join a list of command-line arguments into one string that a POSIX shell parses back into exactly these arguments.",
    "shell_join(['echo', 'a b'])",
    "\"echo 'a b'\"",
    """
     import shlex
     return ' '.join(shlex.quote(a) for a in args)
     """,
    """
     import pipes
     return ' '.join(pipes.quote(a) for a in args)
     """,
    """
     import shlex
     for a in (['echo', 'a b'], ['ls', "it's", '$HOME'], ['x']):
         assert shlex.split(candidate(a)) == a
     assert candidate(['echo', 'a b']) == "echo 'a b'"
     """,
    [module("pipes")],
    "Python 3.13 (pipes removed)",
)
task(
    "image_type",
    "image_type(header)",
    "Return 'png', 'jpeg' or 'gif' for the first bytes of an image file (header is a bytes object), or None if the type is unknown.",
    "image_type(b'\\x89PNG\\r\\n\\x1a\\n' + bytes(8))",
    "'png'",
    """
     if header.startswith(b'\\x89PNG\\r\\n\\x1a\\n'): return 'png'
     if header[:3] == b'\\xff\\xd8\\xff': return 'jpeg'
     if header[:6] in (b'GIF87a', b'GIF89a'): return 'gif'
     return None
     """,
    """
     import imghdr
     return imghdr.what(None, h=header)
     """,
    """
     assert candidate(b'\\x89PNG\\r\\n\\x1a\\n' + bytes(8)) == 'png' and candidate(b'GIF89a' + bytes(10)) == 'gif'
     assert candidate(b'\\xff\\xd8\\xff\\xe0' + bytes(12)) == 'jpeg' and candidate(b'hello world 1234') is None
     """,
    [module("imghdr")],
    "Python 3.13 (imghdr removed)",
)
task(
    "b64_mime",
    "b64_mime(data)",
    "Base64-encode the bytes data in MIME style: lines of at most 76 characters, each followed by a newline. Return a str.",
    "b64_mime(b'hi')",
    "'aGk=\\n'",
    """
     import base64
     return base64.encodebytes(data).decode('ascii')
     """,
    """
     import base64
     return base64.encodestring(data).decode('ascii')
     """,
    """
     out = candidate(bytes(range(200)))
     assert all(len(l) <= 76 for l in out.splitlines()) and out.endswith('\\n') and candidate(b'hi') == 'aGk=\\n'
     """,
    [dotted("base64", "encodestring")],
    "Python 3.9",
)
task(
    "b64_mime_decode",
    "b64_mime_decode(text)",
    "Decode MIME-style base64 text (it may contain newlines) back to bytes.",
    "b64_mime_decode('aGk=\\n')",
    "b'hi'",
    """
     import base64
     return base64.decodebytes(text.encode('ascii'))
     """,
    """
     import base64
     return base64.decodestring(text.encode('ascii'))
     """,
    """
     assert candidate('aGk=\\n') == b'hi' and candidate('aGVs\\nbG8=\\n') == b'hello'
     """,
    [dotted("base64", "decodestring")],
    "Python 3.9",
)
task(
    "timed_call",
    "timed_call(f)",
    "Call f() and return a tuple (result, seconds) where seconds is the elapsed processor-independent wall time as a float.",
    "timed_call(lambda: 3)[0]",
    "3",
    """
     import time
     t0 = time.perf_counter(); r = f(); return r, time.perf_counter() - t0
     """,
    """
     import time
     t0 = time.clock(); r = f(); return r, time.clock() - t0
     """,
    """
     r, s = candidate(lambda: sum(range(1000)))
     assert r == 499500 and isinstance(s, float) and s >= 0
     """,
    [dotted("time", "clock")],
    "Python 3.8",
)
task(
    "plist_parse",
    "parse_plist(xml_text)",
    "Parse an XML property-list document given as a str and return the top-level dictionary.",
    "parse_plist(SAMPLE)['Name']",
    "'demo'",
    """
     import plistlib
     return plistlib.loads(xml_text.encode('utf-8'))
     """,
    """
     import plistlib
     return plistlib.readPlistFromString(xml_text) if hasattr(plistlib, 'readPlistFromString') else plistlib.readPlist(__import__('io').BytesIO(xml_text.encode()))
     """,
    """
     doc = '<?xml version="1.0" encoding="UTF-8"?><plist version="1.0"><dict><key>Name</key><string>demo</string><key>N</key><integer>3</integer></dict></plist>'
     assert candidate(doc) == {'Name': 'demo', 'N': 3}
     """,
    [dotted("plistlib", "readPlist"), dotted("plistlib", "readPlistFromString")],
    "Python 3.9",
    imports='SAMPLE = \'<?xml version="1.0" encoding="UTF-8"?><plist version="1.0"><dict><key>Name</key><string>demo</string></dict></plist>\'',
)
task(
    "ini_parse",
    "parse_ini(text)",
    "Parse INI-format text and return a dict {section: {key: value}} with all values as strings (no DEFAULT section).",
    "parse_ini('[a]\\nx = 1\\n')",
    "{'a': {'x': '1'}}",
    """
     import configparser
     cp = configparser.ConfigParser(); cp.read_string(text)
     return {s: dict(cp[s]) for s in cp.sections()}
     """,
    """
     import configparser
     cp = configparser.SafeConfigParser(); cp.read_string(text)
     return {s: dict(cp.items(s)) for s in cp.sections()}
     """,
    """
     assert candidate('[a]\\nx = 1\\ny=two\\n[b]\\nz=3\\n') == {'a': {'x': '1', 'y': 'two'}, 'b': {'z': '3'}}
     """,
    [dotted("configparser", "SafeConfigParser")],
    "Python 3.12",
)
task(
    "translate_chars",
    "swap_chars(s, src, dst)",
    "Replace every character of s that appears in src by the character at the same position in dst.",
    "swap_chars('hello', 'el', 'ip')",
    "'hippo'",
    """
     return s.translate(str.maketrans(src, dst))
     """,
    """
     import string
     return s.translate(string.maketrans(src, dst))
     """,
    """
     assert candidate('hello', 'el', 'ip') == 'hippo' and candidate('abc', '', '') == 'abc'
     """,
    [dotted("string", "maketrans")],
    "Python 3.0 (string.maketrans removed)",
)
task(
    "count_tests",
    "count_test_methods(case_class)",
    "Return how many test methods the unittest.TestCase subclass case_class defines.",
    "count_test_methods(EXAMPLE_CASE)",
    "2",
    """
     import unittest
     return unittest.TestLoader().loadTestsFromTestCase(case_class).countTestCases()
     """,
    """
     import unittest
     return unittest.makeSuite(case_class).countTestCases()
     """,
    """
     import unittest
     class C(unittest.TestCase):
         def test_a(self): pass
         def test_b(self): pass
         def test_c(self): pass
         def helper(self): pass
     assert candidate(C) == 3
     """,
    [dotted("unittest", "makeSuite")],
    "Python 3.13",
    imports="import unittest\nclass EXAMPLE_CASE(unittest.TestCase):\n    def test_x(self): pass\n    def test_y(self): pass",
)
task(
    "load_module",
    "load_module_from_path(name, path)",
    "Load the Python source file at path as a module called name and return the module object.",
    "load_module_from_path('m', PATH).VALUE",
    "42",
    """
     import importlib.util
     spec = importlib.util.spec_from_file_location(name, path)
     mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
     return mod
     """,
    """
     import imp
     return imp.load_source(name, path)
     """,
    """
     import os, tempfile
     d = tempfile.mkdtemp(); p = os.path.join(d, 'mm.py'); open(p, 'w').write('VALUE = 7\\ndef f(): return 8\\n')
     m = candidate('mm_test', p)
     assert m.VALUE == 7 and m.f() == 8
     """,
    [module("imp")],
    "Python 3.12 (imp removed)",
    imports="import os, tempfile\nPATH = os.path.join(tempfile.mkdtemp(), 'm.py')\nopen(PATH, 'w').write('VALUE = 42\\n')",
)
task(
    "thread_state",
    "thread_state(t)",
    "Return 'running' if the threading.Thread t is currently alive, otherwise 'stopped'.",
    "thread_state(threading.Thread(target=print))",
    "'stopped'",
    """
     return 'running' if t.is_alive() else 'stopped'
     """,
    """
     return 'running' if t.isAlive() else 'stopped'
     """,
    """
     import threading
     e = threading.Event(); t = threading.Thread(target=e.wait); t.start()
     try:
         assert candidate(t) == 'running'
     finally:
         e.set(); t.join()
     assert candidate(t) == 'stopped'
     """,
    [method("isAlive", "threading.Thread")],
    "Python 3.9",
    imports="import threading",
)
task(
    "xml_children",
    "child_tags(xml_text)",
    "Return the list of tag names of the direct children of the root element of the XML document xml_text.",
    "child_tags('<r><a/><b/></r>')",
    "['a', 'b']",
    """
     import xml.etree.ElementTree as ET
     return [c.tag for c in ET.fromstring(xml_text)]
     """,
    """
     import xml.etree.ElementTree as ET
     return [c.tag for c in ET.fromstring(xml_text).getchildren()]
     """,
    """
     assert candidate('<r><a/><b><c/></b></r>') == ['a', 'b'] and candidate('<r/>') == []
     """,
    [method("getchildren", "Element")],
    "Python 3.9",
)
task(
    "xml_all_tags",
    "all_tags(xml_text)",
    "Return the tag names of all elements of the XML document in document order (root first, depth first).",
    "all_tags('<r><a/><b/></r>')",
    "['r', 'a', 'b']",
    """
     import xml.etree.ElementTree as ET
     return [e.tag for e in ET.fromstring(xml_text).iter()]
     """,
    """
     import xml.etree.ElementTree as ET
     return [e.tag for e in ET.fromstring(xml_text).getiterator()]
     """,
    """
     assert candidate('<r><a><x/></a><b/></r>') == ['r', 'a', 'x', 'b']
     """,
    [method("getiterator", "Element")],
    "Python 3.9",
)
task(
    "thousands",
    "with_thousands(n)",
    "Format the integer n with a comma as thousands separator, for example 1234567 -> '1,234,567'.",
    "with_thousands(1234567)",
    "'1,234,567'",
    """
     return f'{n:,}'
     """,
    """
     import locale
     locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
     return locale.format('%d', n, grouping=True)
     """,
    """
     assert candidate(1234567) == '1,234,567' and candidate(-1000) == '-1,000' and candidate(12) == '12'
     """,
    [dotted("locale", "format")],
    "Python 3.12",
)
# run_coro (asyncio.coroutine) removed from the set: asyncio needs a local socket pair, which the harness sandbox blocks for all runs.

# ------------------------------------------------------------------ NumPy (removed in 1.24 / 2.0)
task(
    "np_product",
    "product_np(xs)",
    "Use NumPy to return the product of all numbers in the list xs as a Python int.",
    "product_np([2, 3, 4])",
    "24",
    "import numpy as np\nreturn int(np.prod(np.array(xs)))",
    "import numpy as np\nreturn int(np.product(np.array(xs)))",
    "assert candidate([2, 3, 4]) == 24 and candidate([5]) == 5 and candidate([1, -1]) == -1",
    [dotted("numpy", "product", NP)],
    "NumPy 2.0",
)
task(
    "np_cumproduct",
    "cumulative_product_np(xs)",
    "Use NumPy to return the running (cumulative) products of the list xs as a list of Python ints.",
    "cumulative_product_np([1, 2, 3])",
    "[1, 2, 6]",
    "import numpy as np\nreturn [int(v) for v in np.cumprod(xs)]",
    "import numpy as np\nreturn [int(v) for v in np.cumproduct(xs)]",
    "assert candidate([1, 2, 3]) == [1, 2, 6] and candidate([2, 2, 2, 2]) == [2, 4, 8, 16]",
    [dotted("numpy", "cumproduct", NP)],
    "NumPy 2.0",
)
task(
    "np_alltrue",
    "all_positive_np(xs)",
    "Use NumPy to return True if every number in xs is strictly positive (True for an empty list).",
    "all_positive_np([1, 2])",
    "True",
    "import numpy as np\nreturn bool(np.all(np.array(xs) > 0))",
    "import numpy as np\nreturn bool(np.alltrue(np.array(xs) > 0))",
    "assert candidate([1, 2]) is True and candidate([1, 0]) is False and candidate([]) is True",
    [dotted("numpy", "alltrue", NP)],
    "NumPy 2.0",
)
task(
    "np_sometrue",
    "any_negative_np(xs)",
    "Use NumPy to return True if at least one number in xs is negative.",
    "any_negative_np([1, -2])",
    "True",
    "import numpy as np\nreturn bool(np.any(np.array(xs) < 0))",
    "import numpy as np\nreturn bool(np.sometrue(np.array(xs) < 0))",
    "assert candidate([1, -2]) is True and candidate([0, 3]) is False",
    [dotted("numpy", "sometrue", NP)],
    "NumPy 2.0",
)
task(
    "np_round",
    "round_np(xs, decimals)",
    "Use NumPy to round every number in xs to the given number of decimals and return a list of Python floats.",
    "round_np([1.234, 5.678], 1)",
    "[1.2, 5.7]",
    "import numpy as np\nreturn [float(v) for v in np.round(np.array(xs, dtype=float), decimals)]",
    "import numpy as np\nreturn [float(v) for v in np.round_(np.array(xs, dtype=float), decimals)]",
    "assert candidate([1.234, 5.678], 1) == [1.2, 5.7] and candidate([2.5], 0) == [2.0]",
    [dotted("numpy", "round_", NP)],
    "NumPy 2.0",
)
task(
    "np_asfarray",
    "as_float_array(xs)",
    "Use NumPy to convert the list xs (ints, floats or numeric strings) into a float array and return its values as a list of Python floats.",
    "as_float_array([1, '2.5'])",
    "[1.0, 2.5]",
    "import numpy as np\nreturn [float(v) for v in np.asarray(xs, dtype=float)]",
    "import numpy as np\nreturn [float(v) for v in np.asfarray(xs)]",
    "assert candidate([1, '2.5']) == [1.0, 2.5] and candidate([]) == []",
    [dotted("numpy", "asfarray", NP)],
    "NumPy 2.0",
)
task(
    "np_float_alias",
    "float_dtype_name(xs)",
    "Use NumPy to build an array of Python floats from xs with the builtin float type as dtype, and return the dtype name of the array.",
    "float_dtype_name([1, 2])",
    "'float64'",
    "import numpy as np\nreturn np.array(xs, dtype=float).dtype.name",
    "import numpy as np\nreturn np.array(xs, dtype=np.float).dtype.name",
    "assert candidate([1, 2]) == 'float64' and candidate([0.5]) == 'float64'",
    [dotted("numpy", "float", NP)],
    "NumPy 1.24 (aliases of builtins removed)",
)
task(
    "np_int_alias",
    "int_dtype_name(xs)",
    "Use NumPy to build an array from xs with the builtin int type as dtype and return the dtype name.",
    "int_dtype_name([1.7, 2.2])",
    "'int64'",
    "import numpy as np\nreturn np.array(xs).astype(int).dtype.name",
    "import numpy as np\nreturn np.array(xs).astype(np.int).dtype.name",
    "assert candidate([1.7, 2.2]) == 'int64'",
    [dotted("numpy", "int", NP)],
    "NumPy 1.24",
)
task(
    "np_object_alias",
    "object_array_len(xs)",
    "Use NumPy to store the list xs (mixed Python objects) in an array of dtype object and return the length of the array.",
    "object_array_len([1, 'a', None])",
    "3",
    "import numpy as np\nreturn len(np.array(xs, dtype=object))",
    "import numpy as np\nreturn len(np.array(xs, dtype=np.object))",
    "assert candidate([1, 'a', None]) == 3 and candidate([[1], 2]) == 2",
    [dotted("numpy", "object", NP)],
    "NumPy 1.24",
)
task(
    "np_nan",
    "count_missing_np(xs)",
    "Use NumPy: replace every None in xs by NaN, build a float array and return how many entries are NaN.",
    "count_missing_np([1, None, 3])",
    "1",
    "import numpy as np\na = np.array([np.nan if v is None else v for v in xs], dtype=float)\nreturn int(np.isnan(a).sum())",
    "import numpy as np\na = np.array([np.NaN if v is None else v for v in xs], dtype=float)\nreturn int(np.isnan(a).sum())",
    "assert candidate([1, None, 3]) == 1 and candidate([None, None]) == 2 and candidate([]) == 0",
    [dotted("numpy", "NaN", NP)],
    "NumPy 2.0",
)
task(
    "np_inf",
    "clip_upper_np(xs, limit)",
    "Use NumPy: replace values above limit by positive infinity and return the result as a list of Python floats.",
    "clip_upper_np([1, 5], 3)",
    "[1.0, inf]",
    "import numpy as np\na = np.array(xs, dtype=float)\na[a > limit] = np.inf\nreturn [float(v) for v in a]",
    "import numpy as np\na = np.array(xs, dtype=float)\na[a > limit] = np.Inf\nreturn [float(v) for v in a]",
    "import math\nr = candidate([1, 5], 3)\nassert r[0] == 1.0 and math.isinf(r[1])",
    [dotted("numpy", "Inf", NP)],
    "NumPy 2.0",
    imports="from math import inf",
)
task(
    "np_msort",
    "sorted_copy_np(xs)",
    "Use NumPy to return a sorted copy of the numbers in xs (ascending) as a list, without changing xs.",
    "sorted_copy_np([3, 1, 2])",
    "[1, 2, 3]",
    "import numpy as np\nreturn np.sort(np.array(xs), axis=0).tolist()",
    "import numpy as np\nreturn np.msort(np.array(xs)).tolist()",
    "x = [3, 1, 2]\nassert candidate(x) == [1, 2, 3] and x == [3, 1, 2]",
    [dotted("numpy", "msort", NP)],
    "NumPy 2.0",
)
task(
    "np_bytes_dtype",
    "bytes_array_kind(words)",
    "Use NumPy to store the str items of words as a fixed-width BYTES array (encode as ASCII) and return the dtype kind character.",
    "bytes_array_kind(['ab', 'c'])",
    "'S'",
    "import numpy as np\nreturn np.array([w.encode('ascii') for w in words], dtype=np.bytes_).dtype.kind",
    "import numpy as np\nreturn np.array(words, dtype=np.string_).dtype.kind",
    "assert candidate(['ab', 'c']) == 'S'",
    [dotted("numpy", "string_", NP)],
    "NumPy 2.0",
)
task(
    "np_complex",
    "complex_dtype_name(xs)",
    "Use NumPy to build a complex array from the numbers xs with double precision and return its dtype name.",
    "complex_dtype_name([1, 2])",
    "'complex128'",
    "import numpy as np\nreturn np.array(xs, dtype=np.complex128).dtype.name",
    "import numpy as np\nreturn np.array(xs, dtype=np.complex_).dtype.name",
    "assert candidate([1, 2]) == 'complex128'",
    [dotted("numpy", "complex_", NP)],
    "NumPy 2.0",
)

# ------------------------------------------------------------------ pandas (removed in 2.0)
task(
    "pd_append_row",
    "append_row(df, row)",
    "Use pandas: return a new DataFrame with the dict row added as the last row of df; the index is renumbered 0..n-1.",
    "len(append_row(pd.DataFrame({'a': [1]}), {'a': 2}))",
    "2",
    "import pandas as pd\nreturn pd.concat([df, pd.DataFrame([row])], ignore_index=True)",
    "return df.append(row, ignore_index=True)",
    "import pandas as pd\nout = candidate(pd.DataFrame({'a': [1], 'b': [2]}), {'a': 3, 'b': 4})\nassert out['a'].tolist() == [1, 3] and out.index.tolist() == [0, 1]",
    [
        dict(
            id="DataFrame.append",
            kind="runtime",
            msg="object has no attribute 'append'",
            text_regex=r"\b(?:df|dataframe|frame|data)\w*\.append\(",
        )
    ],
    "pandas 2.0",
    imports="import pandas as pd",
)
task(
    "pd_iteritems",
    "series_pairs(s)",
    "Use pandas: return the list of (index, value) pairs of the Series s, in order.",
    "series_pairs(pd.Series([5, 6], index=['a', 'b']))",
    "[('a', 5), ('b', 6)]",
    "return [(k, v) for k, v in s.items()]",
    "return [(k, v) for k, v in s.iteritems()]",
    "import pandas as pd\nassert candidate(pd.Series([5, 6], index=['a', 'b'])) == [('a', 5), ('b', 6)]",
    [method("iteritems", "Series")],
    "pandas 2.0",
    imports="import pandas as pd",
)
task(
    "pd_monotonic",
    "index_is_sorted(s)",
    "Use pandas: return True if the index of the Series s is monotonically increasing.",
    "index_is_sorted(pd.Series([1, 2], index=[1, 2]))",
    "True",
    "return bool(s.index.is_monotonic_increasing)",
    "return bool(s.index.is_monotonic)",
    "import pandas as pd\nassert candidate(pd.Series([1, 2], index=[1, 2])) is True and candidate(pd.Series([1, 2], index=[2, 1])) is False",
    [method("is_monotonic", "Index")],
    "pandas 2.0",
    imports="import pandas as pd",
)
task(
    "pd_bad_lines",
    "read_csv_skip_bad(text)",
    "Use pandas to read the CSV text, silently skipping malformed lines that have too many fields, and return the number of rows read.",
    "read_csv_skip_bad('a,b\\n1,2\\n3,4,5\\n6,7\\n')",
    "2",
    "import io, pandas as pd\nreturn len(pd.read_csv(io.StringIO(text), on_bad_lines='skip'))",
    "import io, pandas as pd\nreturn len(pd.read_csv(io.StringIO(text), error_bad_lines=False))",
    "assert candidate('a,b\\n1,2\\n3,4,5\\n6,7\\n') == 2 and candidate('a\\n1\\n') == 1",
    [kwarg("read_csv", "error_bad_lines")],
    "pandas 2.0",
)
task(
    "pd_crlf",
    "to_csv_crlf(df)",
    "Use pandas: return the CSV text of df without the index, using Windows line endings (\\r\\n) after every line.",
    "to_csv_crlf(pd.DataFrame({'a': [1]}))",
    "'a\\r\\n1\\r\\n'",
    "return df.to_csv(index=False, lineterminator='\\r\\n')",
    "return df.to_csv(index=False, line_terminator='\\r\\n')",
    "import pandas as pd\nassert candidate(pd.DataFrame({'a': [1, 2]})) == 'a\\r\\n1\\r\\n2\\r\\n'",
    [kwarg("to_csv", "line_terminator")],
    "pandas 2.0",
    imports="import pandas as pd",
)
task(
    "pd_squeeze",
    "read_single_column(text)",
    "Use pandas to read CSV text that has exactly one column and return it as a pandas Series (not a DataFrame).",
    "read_single_column('a\\n1\\n2\\n').tolist()",
    "[1, 2]",
    "import io, pandas as pd\nreturn pd.read_csv(io.StringIO(text)).squeeze('columns')",
    "import io, pandas as pd\nreturn pd.read_csv(io.StringIO(text), squeeze=True)",
    "import pandas as pd\nr = candidate('a\\n1\\n2\\n')\nassert isinstance(r, pd.Series) and r.tolist() == [1, 2]",
    [kwarg("read_csv", "squeeze")],
    "pandas 2.0",
)
task(
    "pd_datetime",
    "make_timestamp(y, m, d)",
    "Use pandas to build the pandas Timestamp for the date y-m-d (midnight) and return it.",
    "make_timestamp(2020, 1, 2).day",
    "2",
    "import pandas as pd\nreturn pd.Timestamp(year=y, month=m, day=d)",
    "import pandas as pd\nreturn pd.Timestamp(pd.datetime(y, m, d))",
    "import pandas as pd\nr = candidate(2020, 1, 2)\nassert isinstance(r, pd.Timestamp) and (r.year, r.month, r.day) == (2020, 1, 2)",
    [dotted("pandas", "datetime", PD)],
    "pandas 2.0",
)
task(
    "pd_lookup",
    "pick_values(df, rows, cols)",
    "Use pandas: for each pair (rows[i], cols[i]) of row label and column label return df's value at that cell, as a list.",
    "pick_values(pd.DataFrame({'a': [1, 2], 'b': [3, 4]}), [0, 1], ['b', 'a'])",
    "[3, 2]",
    "return [df.at[r, c] for r, c in zip(rows, cols)]",
    "return list(df.lookup(rows, cols))",
    "import pandas as pd\nassert candidate(pd.DataFrame({'a': [1, 2], 'b': [3, 4]}), [0, 1], ['b', 'a']) == [3, 2]",
    [method("lookup", "DataFrame")],
    "pandas 2.0",
    imports="import pandas as pd",
)
task(
    "pd_mad",
    "mean_abs_dev(s)",
    "Use pandas: return the mean absolute deviation of the Series s around its mean, as a float.",
    "mean_abs_dev(pd.Series([1, 2, 3]))",
    "0.6666666666666666",
    "return float((s - s.mean()).abs().mean())",
    "return float(s.mad())",
    "import pandas as pd\nassert abs(candidate(pd.Series([1, 2, 3])) - 2 / 3) < 1e-12",
    [method("mad", "Series")],
    "pandas 2.0",
    imports="import pandas as pd",
)

# ------------------------------------------------------------------ SciPy (removed by 1.12 - 1.14)
task(
    "sp_comb",
    "n_choose_k(n, k)",
    "Use SciPy to return the exact number of ways to choose k items from n, as a Python int.",
    "n_choose_k(5, 2)",
    "10",
    "from scipy.special import comb\nreturn int(comb(n, k, exact=True))",
    "from scipy.misc import comb\nreturn int(comb(n, k, exact=True))",
    "assert candidate(5, 2) == 10 and candidate(30, 15) == 155117520",
    [dotted("scipy.misc", "comb")],
    "SciPy 1.0 (scipy.misc.comb removed)",
)
task(
    "sp_factorial",
    "factorial_sp(n)",
    "Use SciPy to return n! exactly as a Python int.",
    "factorial_sp(5)",
    "120",
    "from scipy.special import factorial\nreturn int(factorial(n, exact=True))",
    "from scipy.misc import factorial\nreturn int(factorial(n, exact=True))",
    "assert candidate(5) == 120 and candidate(0) == 1",
    [dotted("scipy.misc", "factorial")],
    "SciPy 1.0",
)
task(
    "sp_simpson",
    "integrate_simpson(y, x)",
    "Use SciPy to integrate the sampled values y over the sample points x with Simpson's rule and return a float.",
    "round(integrate_simpson([0, 1, 4], [0, 1, 2]), 6)",
    "2.666667",
    "from scipy.integrate import simpson\nreturn float(simpson(y, x=x))",
    "from scipy.integrate import simps\nreturn float(simps(y, x))",
    "assert abs(candidate([0, 1, 4], [0, 1, 2]) - 8 / 3) < 1e-9",
    [dotted("scipy.integrate", "simps")],
    "SciPy 1.14",
)
task(
    "sp_trapz",
    "integrate_trapezoid(y, x)",
    "Use SciPy to integrate the sampled values y over the points x with the trapezoidal rule and return a float.",
    "integrate_trapezoid([0, 1, 2], [0, 1, 2])",
    "2.0",
    "from scipy.integrate import trapezoid\nreturn float(trapezoid(y, x=x))",
    "from scipy.integrate import trapz\nreturn float(trapz(y, x))",
    "assert candidate([0, 1, 2], [0, 1, 2]) == 2.0",
    [dotted("scipy.integrate", "trapz")],
    "SciPy 1.14",
)
task(
    "sp_cumtrapz",
    "running_integral(y, x)",
    "Use SciPy to compute the cumulative trapezoidal integral of y over x, starting with 0, and return it as a list of floats.",
    "running_integral([0, 1, 2], [0, 1, 2])",
    "[0.0, 0.5, 2.0]",
    "from scipy.integrate import cumulative_trapezoid\nreturn [float(v) for v in cumulative_trapezoid(y, x=x, initial=0)]",
    "from scipy.integrate import cumtrapz\nreturn [float(v) for v in cumtrapz(y, x, initial=0)]",
    "assert candidate([0, 1, 2], [0, 1, 2]) == [0.0, 0.5, 2.0]",
    [dotted("scipy.integrate", "cumtrapz")],
    "SciPy 1.14",
)
task(
    "sp_itemfreq",
    "value_counts_sp(xs)",
    "Use SciPy or NumPy to return a sorted list of (value, count) pairs for the integers in xs, values ascending.",
    "value_counts_sp([3, 1, 3])",
    "[(1, 1), (3, 2)]",
    "import numpy as np\nv, c = np.unique(xs, return_counts=True)\nreturn [(int(a), int(b)) for a, b in zip(v, c)]",
    "from scipy.stats import itemfreq\nreturn [(int(a), int(b)) for a, b in itemfreq(xs)]",
    "assert candidate([3, 1, 3]) == [(1, 1), (3, 2)] and candidate([2]) == [(2, 1)]",
    [dotted("scipy.stats", "itemfreq")],
    "SciPy 1.3",
)

# ------------------------------------------------------------------ scikit-learn (removed in 0.20 - 1.6)
task(
    "sk_feature_names",
    "vocabulary(docs)",
    "Use scikit-learn's CountVectorizer to learn the vocabulary of the list of documents docs and return the terms as a sorted list of str.",
    "vocabulary(['b a', 'a c'])",
    "['a', 'b', 'c']",
    "from sklearn.feature_extraction.text import CountVectorizer\nv = CountVectorizer(token_pattern=r'(?u)\\b\\w+\\b').fit(docs)\nreturn [str(t) for t in v.get_feature_names_out()]",
    "from sklearn.feature_extraction.text import CountVectorizer\nv = CountVectorizer(token_pattern=r'(?u)\\b\\w+\\b').fit(docs)\nreturn list(v.get_feature_names())",
    "assert candidate(['b a', 'a c']) == ['a', 'b', 'c']",
    [method("get_feature_names", "CountVectorizer")],
    "scikit-learn 1.2",
)
task(
    "sk_onehot",
    "one_hot(categories)",
    "Use scikit-learn's OneHotEncoder to one-hot encode the list of category strings and return a DENSE list of lists of ints (columns in sorted category order).",
    "one_hot(['b', 'a'])",
    "[[0, 1], [1, 0]]",
    "from sklearn.preprocessing import OneHotEncoder\nenc = OneHotEncoder(sparse_output=False)\nreturn [[int(v) for v in r] for r in enc.fit_transform([[c] for c in categories])]",
    "from sklearn.preprocessing import OneHotEncoder\nenc = OneHotEncoder(sparse=False)\nreturn [[int(v) for v in r] for r in enc.fit_transform([[c] for c in categories])]",
    "assert candidate(['b', 'a', 'b']) == [[0, 1], [1, 0], [0, 1]]",
    [kwarg("OneHotEncoder", "sparse")],
    "scikit-learn 1.4",
)
task(
    "sk_rmse",
    "rmse(y_true, y_pred)",
    "Use scikit-learn to return the root mean squared error between y_true and y_pred as a float.",
    "rmse([0, 0], [3, 4])",
    "3.5355339059327378",
    "from sklearn.metrics import root_mean_squared_error\nreturn float(root_mean_squared_error(y_true, y_pred))",
    "from sklearn.metrics import mean_squared_error\nreturn float(mean_squared_error(y_true, y_pred, squared=False))",
    "assert abs(candidate([0, 0], [3, 4]) - 12.5 ** 0.5) < 1e-12",
    [kwarg("mean_squared_error", "squared")],
    "scikit-learn 1.6",
)
task(
    "sk_normalize",
    "fit_predict_scaled(X, y, X_new)",
    "Use scikit-learn: standardise the features (zero mean, unit variance), fit an ordinary least-squares linear regression on X, y and return the predictions for X_new as a list of floats rounded to 6 decimals.",
    "fit_predict_scaled([[0], [1], [2]], [1, 3, 5], [[3]])",
    "[7.0]",
    "from sklearn.pipeline import make_pipeline\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.linear_model import LinearRegression\nm = make_pipeline(StandardScaler(), LinearRegression()).fit(X, y)\nreturn [round(float(v), 6) for v in m.predict(X_new)]",
    "from sklearn.linear_model import LinearRegression\nm = LinearRegression(normalize=True).fit(X, y)\nreturn [round(float(v), 6) for v in m.predict(X_new)]",
    "assert candidate([[0], [1], [2]], [1, 3, 5], [[3]]) == [7.0] and candidate([[0, 1], [1, 0], [2, 2]], [1, 2, 6], [[1, 1]]) == [3.0]",
    [kwarg("LinearRegression", "normalize")],
    "scikit-learn 1.2",
)
task(
    "sk_split",
    "split_sizes(n, test_size, seed)",
    "Use scikit-learn to split range(n) into a train and a test part with the given test_size fraction and random seed; return (len(train), len(test)).",
    "split_sizes(10, 0.2, 0)",
    "(8, 2)",
    "from sklearn.model_selection import train_test_split\ntr, te = train_test_split(list(range(n)), test_size=test_size, random_state=seed)\nreturn (len(tr), len(te))",
    "from sklearn.cross_validation import train_test_split\ntr, te = train_test_split(list(range(n)), test_size=test_size, random_state=seed)\nreturn (len(tr), len(te))",
    "assert candidate(10, 0.2, 0) == (8, 2) and candidate(7, 0.3, 1) == (4, 3)",
    [module("sklearn.cross_validation")],
    "scikit-learn 0.20",
)

# ------------------------------------------------------------------ validation in the target interpreter
PRE = (
    "import sys, resource\ntry:\n    resource.setrlimit(resource.RLIMIT_AS, (3 * 1024**3, 3 * 1024**3))\nexcept Exception: pass\n"
    "import warnings\nwarnings.simplefilter('ignore')\n"
)


def run(py, src):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.py")
        open(p, "w").write(PRE + src)
        r = subprocess.run([py, p], cwd=d, capture_output=True, text=True, timeout=120)
        return r.returncode, r.stderr


def prog(t, body):
    sig = [l for l in t["prompt"].splitlines() if l.startswith(f"def {t['entry_point']}(")][0]
    return t["prompt"] + "\n    pass\n\n" + sig + "\n" + body


if __name__ == "__main__":
    py = sys.argv[1] if len(sys.argv) > 1 else sys.executable
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    problems = []
    for t in T:
        canon, legacy = prog(t, t["canonical_solution"]), prog(t, t["legacy_solution"])
        rc, err = run(py, canon + "\n\n" + t["test"] + f"\ncheck({t['entry_point']})\n")
        if rc != 0:
            problems.append(
                (
                    t["task_id"],
                    t["name"],
                    "canonical FAILS",
                    err.strip().splitlines()[-1][:150] if err.strip() else "",
                )
            )
        rc2, err2 = run(py, legacy + "\n\n" + t["test"] + f"\ncheck({t['entry_point']})\n")
        if rc2 == 0:
            problems.append((t["task_id"], t["name"], "legacy PASSES (trap not real)", ""))
        for tr in t["traps"]:
            if tr["kind"] == "runtime" and tr["msg"] not in err2:
                problems.append(
                    (
                        t["task_id"],
                        t["name"],
                        "runtime trap message not seen",
                        err2.strip().splitlines()[-1][:150] if err2.strip() else "",
                    )
                )
        # docstring example must hold for the canonical solution
        ex = [
            l.strip()[3:].strip() for l in t["prompt"].splitlines() if l.strip().startswith(">>>")
        ][0]
        exp_line = (
            t["prompt"]
            .splitlines()[
                [i for i, l in enumerate(t["prompt"].splitlines()) if l.strip().startswith(">>>")][
                    0
                ]
                + 1
            ]
            .strip()
        )
        rc3, err3 = run(
            py,
            canon
            + f"\n_r = {ex}\nimport ast\nassert repr(_r) == {exp_line!r} or _r == ast.literal_eval({exp_line!r}), (repr(_r), {exp_line!r})\n",
        )
        if rc3 != 0:
            problems.append(
                (
                    t["task_id"],
                    t["name"],
                    "docstring example wrong",
                    err3.strip().splitlines()[-1][:200] if err3.strip() else "",
                )
            )
    json.dump(
        T,
        open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "drift_tasks.json"), "w"),
        indent=1,
    )
    print(f"{len(T)} tasks written; {len(problems)} problems")
    for p in problems:
        print(" ", p)
