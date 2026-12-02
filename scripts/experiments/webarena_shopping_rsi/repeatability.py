"""Normalize storefront observations and map stable browser action identifiers."""
import collections
import inspect
import re
import time
from pathlib import Path

from .artifacts import append, identity, read, write

# Read only browser state available to the authenticated Magento frontend.
HYDRATE = """() => {
    const data = require('Magento_Customer/js/customer-data');
    return new Promise((resolve, reject) => {
        data.reload(['customer', 'cart'], false).done(() => resolve(true))
            .fail(() => reject(new Error('Magento customer sections failed to load')));
    });
}"""
READY = """() => {
    if (document.readyState !== 'complete' || !window.jQuery || jQuery.active ||
        !window.require || !require.defined('Magento_Customer/js/customer-data') ||
        jQuery('.loading-mask:visible').length) return false;
    const data = require('Magento_Customer/js/customer-data');
    if (!data.get('customer')().firstname || data.get('cart')().summary_count == null) return false;
    if (document.body.classList.contains('catalog-product-view')) {
        if (!document.querySelector('h1.page-title') || !document.querySelector('.product-info-main')) return false;
        const reviews = document.querySelector('#product-review-container');
        if (reviews && jQuery('#reviews').is(':visible') &&
            jQuery('.reviews-actions .view').length && !reviews.children.length) return false;
    }
    return true;
}"""
NODE = re.compile(r"^(\s*)\[([^\]]+)\] (.*)$")
NAME = re.compile(r"""^[^\s,]+(?: (?:'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"))?""")


def relabel(tree: str, previous: dict) -> tuple[str, dict, dict]:
    """Name nodes by ancestry, role, accessible name and sibling occurrence."""
    known = previous.copy()
    mapping = {}
    inverse = {}
    path = []
    counts = collections.Counter()
    lines = []
    for line in tree.splitlines():
        match = NODE.match(line)
        body = match[3] if match else line.lstrip()
        depth = len(line) - len(line.lstrip())
        while path and path[-1][0] >= depth:
            path.pop()
        parent = path[-1][1] if path else ()
        label = NAME.match(body)
        key = (parent, label[0] if label else body)
        counts[key] += 1
        key = (*key, counts[key])
        path.append((depth, key))
        if match:
            real = match[2]
            if real not in inverse:
                if key not in known:
                    known[key] = str(len(known) + 1)
                alias = known[key]
                inverse[real] = alias
                mapping[alias] = real
            line = f"{match[1]}[{inverse[real]}] {body}"
        lines.append(line)
    return "\n".join(lines), mapping, known


class BrowserControl:
    def __init__(self, folder: Path, reference: Path):
        self.folder = folder
        self.reference = reference
        self.known = {}
        self.mapping = {}
        self.index = 0

    def action_mapping(self, original):
        from browsergym.core.action import functions
        from browsergym.core.action.parsers import NamedArgument, highlevel_action_parser

        def translate(action):
            calls = sum(highlevel_action_parser.search_string(action).as_list(), [])
            translated = []
            for name, arguments in calls:
                function = getattr(functions, name, None)
                if function is None:
                    raise ValueError(f"Unknown BrowserGym action {name}")
                params = list(inspect.signature(function).parameters)
                rendered = []
                for index, arg in enumerate(arguments):
                    keyword = isinstance(arg, NamedArgument)
                    param = arg.name if keyword else params[index]
                    value = arg.value if keyword else arg
                    if param in ("bid", "from_bid", "to_bid"):
                        if str(value) not in self.mapping:
                            raise ValueError(f"Element [{value}] is absent from the current observation")
                        value = self.mapping[str(value)]
                    rendered.append((param + "=" if keyword else "") + repr(value))
                translated.append(f"{name}({', '.join(rendered)})")
            live = "\n".join(translated)
            append(self.folder/"action_mapping.jsonl", {"canonical": action, "live": live})
            return original(live)
        return translate

    def observe(self, env, agent):
        start = time.monotonic()
        previous = None
        consecutive = 0
        samples = 0
        if self.index == 0:
            env.page.wait_for_function("() => window.require?.defined?.('Magento_Customer/js/customer-data')",
                                       polling=250, timeout=90000)
            env.page.evaluate(HYDRATE)
        while time.monotonic()-start < 90:
            remaining = max(1, int((90-(time.monotonic()-start))*1000))
            env.page.wait_for_function(READY, polling=250, timeout=remaining)
            obs = agent.obs_preprocessor(env._get_obs())
            raw = obs["axtree_txt"]
            tree, mapping, known = relabel(raw, self.known)
            signature = identity([obs["url"],tree])
            consecutive = consecutive + 1 if signature == previous else 1
            previous = signature
            samples += 1
            if consecutive >= 3:
                obs["axtree_txt"] = tree
                # BrowserGym locator errors can contain live IDs from the preceding action.
                reverse = {v:k for k,v in self.mapping.items()}
                obs["last_action_error"] = re.sub(r"""get_by_test_id\((['"])(.*?)\1\)""",
                    lambda m: f"get_by_test_id({m[1]}{reverse.get(m[2],m[2])}{m[1]})", obs["last_action_error"])
                self.mapping, self.known = mapping, known
                append(self.folder/"observations.jsonl", {"observation":self.index,"url":obs["url"],
                       "signature":signature,"raw_tree_hash":identity(raw),"alias_to_live":mapping,
                       "samples":samples,"seconds":time.monotonic()-start})
                self.index += 1
                return obs
            env.page.wait_for_timeout(500)
        raise TimeoutError("Magento accessibility tree did not settle")

    def check_start(self, tokens):
        actual = identity(list(tokens))
        write(self.folder/"first_input.json", {"token_hash":actual, "tokens":len(tokens)})
        if self.reference.exists():
            if read(self.reference)["token_hash"] != actual:
                raise ValueError("First model input differs from the frozen reference before inference")
        else:
            write(self.reference, {"token_hash":actual,"tokens":len(tokens)})
