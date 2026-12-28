"""ForgeV2 shared helpers: repository identity, ledger, Git, gitleaks and dispatch wrappers.

Standard library only. The ledger and delivery records live in the PL's private
state directory, never in a worktree, and every change to the ledger is made
under an exclusive lock with an atomic replace. Specialists run as separate,
fresh Claude processes under the PL's own account (one Claude login), inside
Claude Code's sandbox: bubblewrap for their commands and permission rules for
their file tools. That is weaker than a separate Unix account; see README.md.
"""
import fcntl
import hashlib
import json
import os
import pwd
import re
import socket
import stat
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone

ROLES = ("engineer", "auditor", "tester", "devsecops")
REVIEWERS = ("auditor", "tester", "devsecops")
LIMIT = 4  # executions per specialist per Work Order, including the first (FV2-D008)
PLUGIN = "forgev2"
LIB = os.path.dirname(os.path.realpath(__file__))
WO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,62}$")
SESSION_RE = re.compile(r"^[A-Za-z0-9-]{8,128}$")
OWNER_NAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
PROTECTED_BRANCHES = ("main", "master")
# These are reserved framework installations, never application workspaces.
# Also protect the actual source from which this copy of the plugin is running.
PROTECTED_INSTALLS = ("/srv/forgev2", "/srv/foundry", os.path.dirname(os.path.dirname(LIB)))

# Specialists: fresh `claude -p` processes in Claude Code's sandbox (bubblewrap + socat).
CLAUDE = "/usr/local/bin/claude"
SANDBOX_DEPS = ("/usr/bin/bwrap", "/usr/bin/socat")
PLUGIN_ROOT = os.path.dirname(LIB)
SPECIALIST_TOOLS = {"Read", "Grep", "Glob", "Edit", "Write", "Bash"}
MAX_PROMPT = 256 * 1024

# gitleaks binaries accepted for the commit and push scans (requirement 5).
# Add a digest only after verifying the release checksum; see INSTALL.md.
GITLEAKS_PATHS = ("/usr/local/bin/gitleaks", "/usr/bin/gitleaks")
GITLEAKS_SHA256 = {
    "88f91962aa2f93ac6ab281d553b9e125f5197bbbce38f9f2437f7299c32e5509": "8.30.1 linux x64",
}


class ForgeError(Exception):
    pass


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def require_non_root():
    """Root is the internal-development default (FV2-D026) but must be declared with FORGE_ALLOW_ROOT=1.
    Returns True when running as root under that declaration."""
    if os.geteuid() != 0:
        return False
    if os.environ.get("FORGE_ALLOW_ROOT") == "1":
        return True
    raise ForgeError("ForgeV2 delivery must not run as root without declaring it: set FORGE_ALLOW_ROOT=1 "
                     "(internal development default, FV2-D026)")


# --- Git -----------------------------------------------------------------

_GIT_ENV_DROP = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR",
                 "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT",
                 "GIT_NAMESPACE", "GIT_CEILING_DIRECTORIES", "GIT_EXEC_PATH", "GIT_SSH", "GIT_SSH_COMMAND",
                 "GIT_PROXY_COMMAND", "GIT_ASKPASS")


def _env(extra=None):
    env = {k: v for k, v in os.environ.items()
           if k not in _GIT_ENV_DROP and not k.startswith(("GITLEAKS_", "GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_"))}
    env.update(extra or {})
    env["GIT_OPTIONAL_LOCKS"] = "0"  # after the merge: no caller can turn optional locks back on
    return env


def git_run(*args, cwd=None, env=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=_env(env))


def git(*args, cwd=None, check=True, env=None):
    r = git_run(*args, cwd=cwd, env=env)
    if check and r.returncode != 0:
        raise ForgeError(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout.strip()


IDENTITY_FILE = "/etc/forgev2/identity.json"
_IDENT_BAD = "\x00-\x1f\x7f-\x9f\u061c\u200e\u200f\u2028\u2029\u202a-\u202e\u2066-\u2069<>"  # controls, line and direction marks
_IDENT_NAME = re.compile(f"[^{_IDENT_BAD}]{{1,100}}")
_IDENT_EMAIL = re.compile(f"[^{_IDENT_BAD} @]{{1,100}}@[^{_IDENT_BAD} @]{{1,150}}")


def _git_records_verbatim(name, email):
    """Git cleans an identity before it records it (quotes, a trailing backslash, some
    punctuation at either end). Only an identity Git records exactly as written is accepted,
    so that the ledger and the commits cannot disagree."""
    try:
        (name + email).encode("utf-8")
    except UnicodeEncodeError:
        return False
    env = {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email,
           "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email}
    for var in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
        r = git_run("var", var, cwd="/", env=env)
        if r.returncode:  # not a verdict on the identity: Git itself could not answer here
            raise ForgeError(f"git var {var} failed while checking the configured identity: {r.stderr.strip()}")
        if not r.stdout.startswith(f"{name} <{email}> "):
            return False
    return True


def configured_identity():
    """The author and committer of delivery commits, when the installation names one: a JSON
    file `{"name": ..., "email": ...}` at IDENTITY_FILE (or at FORGE_IDENTITY_FILE; the path used
    is recorded with it). Returns None when there is no such file, or when FORGE_IDENTITY_FILE is
    set and empty: the invoking account's Git identity is then used, as before, and the ledger
    holds no identity. The file and its directory must belong to root or to the invoking account
    and not be writable by anyone else (the directory itself only, as for the gitleaks binary),
    and the file must not be a link. Under a root PL this keeps a mistake out; it is not a
    boundary against the PL."""
    named = os.environ.get("FORGE_IDENTITY_FILE")
    if named == "":  # set and empty: no configured identity, whatever the installation has
        return None
    path = os.path.abspath(named or IDENTITY_FILE)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        if named:
            raise ForgeError(f"FORGE_IDENTITY_FILE names {path}, which does not exist")
        return None
    except OSError as e:
        raise ForgeError(f"{path} must be a regular file, not a link ({e.strerror})")
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ForgeError(f"{path} must be a regular file, not a link")
        for q, s in ((path, st), (os.path.dirname(path), os.stat(os.path.dirname(path)))):
            if s.st_uid not in (0, os.geteuid()) or s.st_mode & 0o022:
                raise ForgeError(f"{q} must belong to root or this account and not be group/world-writable")
        raw = os.read(fd, 4097)
    except OSError as e:
        raise ForgeError(f"{path} cannot be read: {e.strerror}")
    finally:
        os.close(fd)
    try:
        j = json.loads(raw[:4096].decode("utf-8")) if len(raw) <= 4096 else None
    except ValueError as e:
        raise ForgeError(f"{path} is not readable JSON: {e}")
    if not isinstance(j, dict) or set(j) != {"name", "email"} or not all(isinstance(v, str) for v in j.values()):
        raise ForgeError(f'{path} must hold exactly {{"name": "...", "email": "..."}}')
    name, email = j["name"], j["email"]
    if not (_IDENT_NAME.fullmatch(name) and name == name.strip() and _IDENT_EMAIL.fullmatch(email)
            and _git_records_verbatim(name, email)):
        raise ForgeError(f"{path}: the name or the email is not usable as a Git identity "
                         "(Git would not record it exactly as written)")
    return {"name": name, "email": email, "source": path}


def wt_env(d):
    """Git environment for a Work Order worktree. The worktree's own `.git` pointer
    file is never trusted: the PL-recorded Git directory is named explicitly. When the Work
    Order was started with a configured identity, every commit in it carries that one."""
    env = {"GIT_DIR": d["git_dir"], "GIT_WORK_TREE": d["worktree"]}
    ident = d.get("identity")
    if ident:
        env.update(GIT_AUTHOR_NAME=ident["name"], GIT_AUTHOR_EMAIL=ident["email"],
                   GIT_COMMITTER_NAME=ident["name"], GIT_COMMITTER_EMAIL=ident["email"])
    return env


def wgit(d, *args, check=True):
    return git("-c", "core.fsmonitor=false", *args, cwd=d["worktree"], check=check, env=wt_env(d))


def is_ancestor(d, a, b):
    return git_run("-c", "core.fsmonitor=false", "merge-base", "--is-ancestor", a, b,
                   cwd=d["worktree"], env=wt_env(d)).returncode == 0


# --- repository identity -------------------------------------------------

_URL_FORMS = (
    re.compile(r"^https://(?:[^@/:]+@)?github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$"),
    re.compile(r"^ssh://git@github\.com(?::22)?/([^/]+)/([^/]+?)(?:\.git)?/?$"),
    re.compile(r"^git@github\.com:([^/]+)/([^/]+?)(?:\.git)?/?$"),
)


def parse_github_remote(url):
    """Return 'owner/name' (lower-case) for an exact github.com remote, else None.

    Only the three canonical GitHub URL forms are accepted. Look-alike hosts,
    extra path segments, local paths and URLs embedding a password or token are
    rejected rather than pattern-matched on the string 'github.com'.
    """
    url = url.strip()
    for form in _URL_FORMS:
        m = form.match(url)
        if m:
            slug = f"{m.group(1)}/{m.group(2)}"
            if OWNER_NAME_RE.match(slug) and ".." not in slug:
                return slug.lower()
    return None


def check_repo(path, expect, known_commit=None):
    """Verify path is the top level of the expected repository. Returns facts dict."""
    if not OWNER_NAME_RE.match(expect or ""):
        raise ForgeError(f"expected repository must be OWNER/NAME, got {expect!r}")
    path = os.path.realpath(path)
    if not os.path.isdir(path):
        raise ForgeError(f"project root does not exist: {path}")
    r = git_run("rev-parse", "--show-toplevel", cwd=path)
    if r.returncode != 0:
        raise ForgeError(f"not a usable git repository: {path}: {r.stderr.strip()}")
    if os.path.realpath(r.stdout.strip()) != path:
        raise ForgeError(f"{path} is not the repository top level ({r.stdout.strip()})")
    if git("config", "--get-regexp", r"^url\.", cwd=path, check=False):
        raise ForgeError("URL rewriting (url.*.insteadOf / pushInsteadOf) is configured; "
                         "remote identity cannot be verified")
    urls = {}
    for kind, flag in (("fetch", []), ("push", ["--push"])):
        got = git("remote", "get-url", "--all", *flag, "origin", cwd=path, check=False).splitlines()
        if len(got) != 1:
            raise ForgeError(f"origin must have exactly one {kind} URL, found {len(got)}")
        slug = parse_github_remote(got[0])
        if slug != expect.lower():
            raise ForgeError(f"repository identity mismatch: origin {kind} URL resolves to "
                             f"{slug or 'an unrecognised remote'}, expected {expect}")
        urls[kind] = got[0].strip()
    if known_commit:
        if git("cat-file", "-t", known_commit, cwd=path, check=False) != "commit":
            raise ForgeError(f"known commit {known_commit} is not in this repository's history")
    common = os.path.realpath(os.path.join(path, git("rev-parse", "--git-common-dir", cwd=path)))
    return {"root": path, "repo": expect.lower(), "push_url": urls["push"], "common_dir": common}


# --- state locations -----------------------------------------------------

def _private_dir(d):
    os.makedirs(d, mode=0o700, exist_ok=True)
    st = os.stat(d)
    if st.st_uid != os.geteuid() or st.st_mode & 0o077:
        raise ForgeError(f"state directory {d} must be owned by this account with mode 0700")
    return d


def state_dir():
    d = os.environ.get("FORGE_STATE_DIR") or os.path.join(os.path.expanduser("~"), ".local", "state", "forgev2")
    _private_dir(d)
    _private_dir(os.path.join(d, "sessions"))
    _private_dir(os.path.join(d, "ledgers"))
    return d


def ledger_path(root, wo):
    key = hashlib.sha256(os.path.realpath(root).encode()).hexdigest()[:16]
    return os.path.join(state_dir(), "ledgers", key, wo, "ledger.json")


def session_pointer(session_id):
    if not session_id or not SESSION_RE.match(session_id):
        raise ForgeError("missing or invalid Claude session id")
    return os.path.join(state_dir(), "sessions", session_id)


def ledger_for_session(session_id):
    try:
        with open(session_pointer(session_id)) as f:
            p = f.read().strip()
    except (FileNotFoundError, ForgeError):
        return None
    return p if os.path.isfile(p) else None


def bind_session(session_id, path):
    p = session_pointer(session_id)
    _atomic_write(p, path + "\n")


def records_root(root, wo):
    key = hashlib.sha256(os.path.realpath(root).encode()).hexdigest()[:16]
    return os.path.join(state_dir(), "records", key, wo)


def dispatch_dir(ledger):
    """Raw specialist outputs, written only by forge-dispatch, beside the ledger."""
    return os.path.join(os.path.dirname(ledger), "dispatch")


RECORD_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")


def _pl_dir_at(parent_fd, name):
    """Open (creating if absent) a PL-owned directory without following symlinks."""
    try:
        os.mkdir(name, 0o755, dir_fd=parent_fd)
    except FileExistsError:
        pass
    replaced = ForgeError(f"{name} in the worktree record path is not a plain PL-owned directory; "
                          "it was replaced in the worktree - the Work Order must be BLOCKED")
    try:
        fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent_fd)
    except OSError:
        raise replaced
    st = os.fstat(fd)
    if st.st_uid != os.geteuid() or st.st_mode & 0o022:
        os.close(fd)
        raise replaced
    return fd


# --- sealed delivery record ------------------------------------------------
# The record stays in the private state directory and is never written to a worktree.
# Order: forge-ledger close (final ledger bytes), REPORT.md, then forge-ledger seal.
# The manifest (SHA256SUMS) is detached from the ledger and its digest is anchored in a
# separate receipt; the sealed ledger is never rewritten. The seal detects change; it
# does not prevent it (root can write 0400 files).

SEAL_MANIFEST = "SHA256SUMS"
SEAL_EXCLUDED = ("ledger.json.lock",)  # transient lock beside the ledger, never part of the record


def seal_receipt_path(ledger):
    wo_dir = os.path.dirname(ledger)
    key_dir = os.path.dirname(wo_dir)
    return os.path.join(os.path.dirname(os.path.dirname(key_dir)), "seals", os.path.basename(key_dir),
                        os.path.basename(wo_dir) + ".json")


def _regular(path, what):
    st = os.lstat(path)
    if not stat.S_ISREG(st.st_mode):
        raise ForgeError(f"{what} is not a regular file (links and special files are refused): {path}")
    return path


def record_files(d, ledger):
    """The exact record file set: {name: path}. Nothing is followed through a link."""
    rec, files = d["records"], {"ledger.json": _regular(ledger, "ledger")}
    for name in sorted(os.listdir(os.path.dirname(ledger))):
        if name in SEAL_EXCLUDED or name in ("ledger.json", "dispatch"):
            continue
        raise ForgeError(f"unexpected file beside the ledger: {name}")
    disp = dispatch_dir(ledger)
    if os.path.islink(disp):
        raise ForgeError(f"{disp} is a link")
    for name in sorted(os.listdir(disp)) if os.path.isdir(disp) else []:
        if not re.match(r"^[0-9]+-[a-z]+\.json$", name):
            raise ForgeError(f"unexpected file in the dispatch directory: {name}")
        files["dispatch/" + name] = _regular(os.path.join(disp, name), "dispatch output")
    if os.path.islink(rec) or not os.path.isdir(rec):
        raise ForgeError(f"records directory {rec} is missing or a link")
    for name in sorted(os.listdir(rec)):
        p = os.path.join(rec, name)
        if name == SEAL_MANIFEST:
            continue
        if name == "prompts" and os.path.isdir(p) and not os.path.islink(p):
            for q in sorted(os.listdir(p)):
                if not RECORD_NAME.match(q) or not q.endswith(".md"):
                    raise ForgeError(f"unexpected file in the records directory: {os.path.join(p, q)}")
                files["prompts/" + q] = _regular(os.path.join(p, q), "prompt")
        elif name == "REPORT.md":
            files[name] = _regular(p, "report")
        else:
            raise ForgeError(f"unexpected file in the records directory: {p} "
                             "(only REPORT.md and prompts/*.md belong to the record)")
    return files


def _manifest_text(files):
    return "".join(f"{_sha256_file(files[n])}  {n}\n" for n in sorted(files))


def seal_records(d, ledger):
    """Seal the closed record in place. Returns the receipt. The receipt is written last, so
    an interrupted seal leaves no receipt and verification (and publication) fail."""
    if not d.get("outcome"):
        raise ForgeError("close the Work Order before sealing its record")
    rec, receipt = d["records"], seal_receipt_path(ledger)
    if os.path.lexists(receipt) or os.path.lexists(os.path.join(rec, SEAL_MANIFEST)):
        raise ForgeError("the record is already sealed, or a seal was interrupted; it is never re-sealed: "
                         "run forge-ledger verify-records")
    if not os.path.isfile(os.path.join(rec, "REPORT.md")):
        raise ForgeError(f"write the delivery report to {rec}/REPORT.md first")
    files = record_files(d, ledger)
    text = _manifest_text(files)
    _atomic_write(os.path.join(rec, SEAL_MANIFEST), text)
    for p in list(files.values()) + [os.path.join(rec, SEAL_MANIFEST)]:
        os.chmod(p, 0o400)
    for p in (os.path.join(rec, "prompts"), dispatch_dir(ledger), rec):
        if os.path.isdir(p):
            os.chmod(p, 0o500)
    if _manifest_text(files) != text:
        raise ForgeError("the record changed while it was being sealed; the seal is incomplete")
    out = {"wo": d["wo"], "outcome": d["outcome"], "candidate": d["candidate"], "sealed": now(),
           "files": len(files), "records_sha256": hashlib.sha256(text.encode()).hexdigest()}
    _private_dir(os.path.dirname(os.path.dirname(receipt)))
    _private_dir(os.path.dirname(receipt))
    _atomic_write(receipt, _dump(out))
    os.chmod(receipt, 0o400)
    return out


def verify_records(ledger):
    """Read-only check of a sealed record; writes nothing. Returns the receipt or raises."""
    with open(_regular(ledger, "ledger")) as f:
        d = json.load(f)
    receipt = seal_receipt_path(ledger)
    try:
        with open(_regular(receipt, "seal receipt")) as f:
            out = json.load(f)
        with open(_regular(os.path.join(d["records"], SEAL_MANIFEST), "seal manifest"), "rb") as f:
            text = f.read()
    except (OSError, ValueError) as e:
        raise ForgeError(f"the record is not sealed, or its seal is incomplete: {e}")
    if hashlib.sha256(text).hexdigest() != out.get("records_sha256"):
        raise ForgeError("seal mismatch: SHA256SUMS does not match the receipt digest")
    want = dict(reversed(line.split("  ", 1)) for line in text.decode().splitlines())
    files = record_files(d, ledger)
    have = {n: _sha256_file(p) for n, p in files.items()}
    problems = [f"missing {n}" for n in sorted(set(want) - set(have))] + \
        [f"extra {n}" for n in sorted(set(have) - set(want))] + \
        [f"changed {n}" for n in sorted(set(want) & set(have)) if want[n] != have[n]]
    if problems:
        raise ForgeError("seal mismatch: " + "; ".join(problems))
    if (out.get("wo"), out.get("outcome"), out.get("candidate")) != (d["wo"], d["outcome"], d["candidate"]):
        raise ForgeError("seal mismatch: the receipt does not describe this ledger")
    return out


# --- bootstrap from a pre-seal (v0.3.0) closed record ---------------------------
# A record closed by the v0.3.0 engine has no seal. Its files are described by a detached,
# restricted receipt written outside the record. The historical ledger and record are only
# read: nothing is rewritten, re-moded or re-closed, and the receipt never claims a v0.4
# seal or a DELIVERED outcome the ledger does not hold. It supports a publication dry run only.

BOOTSTRAP_KIND = "bootstrap-unsealed-record"


def _restricted_file(path, what):
    st = os.lstat(_regular(path, what))
    if st.st_uid != os.geteuid() or st.st_mode & 0o077:
        raise ForgeError(f"{what} must be owned by this account and closed to group and others: {path}")
    return path


def bootstrap_receipt(ledger, out):
    """Write a detached receipt for a closed, unsealed record. Reads the record; writes only `out`."""
    ledger, out = os.path.realpath(ledger), os.path.realpath(out)
    with locked_ledger(ledger, write=False) as d:
        pass
    if not d.get("outcome"):
        raise ForgeError("the Work Order is not closed; only a closed record gets a bootstrap receipt")
    if os.path.lexists(seal_receipt_path(ledger)) or os.path.lexists(os.path.join(d["records"], SEAL_MANIFEST)):
        raise ForgeError("this record is sealed; use its seal, not a bootstrap receipt")
    for inside in (os.path.dirname(ledger), os.path.realpath(d["records"]), os.path.realpath(d["root"]),
                   os.path.realpath(d["worktree"])):
        if os.path.commonpath([out, inside]) == inside:
            raise ForgeError("the receipt must be written outside the record, the checkout and the worktree")
    text = _manifest_text(record_files(d, ledger))
    body = {"kind": BOOTSTRAP_KIND, "wo": d["wo"], "repo": d["repo"], "outcome": d["outcome"],
            "candidate": d["candidate"], "created": now(), "manifest": text,
            "records_sha256": hashlib.sha256(text.encode()).hexdigest()}
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400)  # never overwritten
    with os.fdopen(fd, "w") as f:
        f.write(_dump(body))
    return {k: v for k, v in body.items() if k != "manifest"}


def verify_bootstrap(ledger, receipt):
    """Read-only: the unsealed record still equals its detached receipt. Returns the receipt."""
    try:
        with open(_restricted_file(receipt, "bootstrap receipt")) as f:
            out = json.load(f)
    except (OSError, ValueError) as e:
        raise ForgeError(f"the bootstrap receipt cannot be read: {e}")
    with locked_ledger(ledger, write=False) as d:
        pass
    if not isinstance(out, dict) or out.get("kind") != BOOTSTRAP_KIND:
        raise ForgeError("not a bootstrap receipt")
    text = out.get("manifest")
    if not isinstance(text, str) or hashlib.sha256(text.encode()).hexdigest() != out.get("records_sha256"):
        raise ForgeError("bootstrap receipt mismatch: its manifest does not match its digest")
    if _manifest_text(record_files(d, ledger)) != text:
        raise ForgeError("bootstrap receipt mismatch: the record changed after the receipt was written")
    if (out.get("wo"), out.get("repo"), out.get("outcome"), out.get("candidate")) != \
            (d["wo"], d["repo"], d["outcome"], d["candidate"]):
        raise ForgeError("bootstrap receipt mismatch: the receipt does not describe this ledger")
    return out


# --- protected checkout integrity (read-only) --------------------------------

def integrity_snapshot(path):
    """Describe a checkout without writing it. Detection only: nothing here stops a root
    process from changing the checkout. Linked worktrees are refused explicitly."""
    path = os.path.realpath(path)
    r = git_run("rev-parse", "--absolute-git-dir", "--git-common-dir", "--show-toplevel", cwd=path)
    if r.returncode != 0:
        raise ForgeError(f"not a Git checkout: {path}")
    gd, common, top = r.stdout.splitlines()
    gd, common = os.path.realpath(gd), os.path.realpath(os.path.join(path, common))
    if os.path.realpath(top) != path:
        raise ForgeError(f"{path} is not the top level of its checkout")
    if gd != common or gd != os.path.join(path, ".git"):
        raise ForgeError(f"{path} is a linked worktree or has a separate Git directory; "
                         "snapshot the main checkout instead")
    snap = {"head": git("rev-parse", "HEAD", cwd=path, check=False),
            "status": git_run("--no-optional-locks", "status", "--porcelain=v1", "--ignored", cwd=path).stdout,
            "refs": git("for-each-ref", "--format=%(refname) %(objectname)", cwd=path, check=False),
            "git_mtime_ns": os.lstat(gd).st_mtime_ns}
    for name in ("HEAD", "index", "config", "packed-refs"):
        p = os.path.join(gd, name)
        snap["sha256_" + name] = _sha256_file(p) if os.path.isfile(p) else None
    hooks = os.path.join(gd, "hooks")
    snap["hooks"] = sorted(os.listdir(hooks)) if os.path.isdir(hooks) else []
    caches = []
    for base, dirs, _ in os.walk(path):
        if ".git" in dirs and base == path:
            dirs.remove(".git")
        caches += [os.path.relpath(os.path.join(base, x), path) for x in dirs if x == "__pycache__"]
    snap["pycache"] = sorted(caches)
    return snap


def integrity_diff(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def engine_checkout():
    return os.path.dirname(PLUGIN_ROOT)


def engine_snapshot():
    try:
        return integrity_snapshot(engine_checkout())
    except (ForgeError, OSError, ValueError) as e:
        return {"unavailable": str(e)[:200]}


# --- shared Claude configuration: measurement only (C-measure) --------------
# Metadata only: no file is opened, no link is followed, no content or hash is taken.
# This measures writes to the shared configuration; it does not isolate specialists from it.

def config_manifest(root=None):
    root, out = root or claude_config_dir(), {}
    if os.path.islink(root) or not os.path.isdir(root):
        return out
    for base, dirs, names in os.walk(root, followlinks=False):
        for n in dirs + names:
            p = os.path.join(base, n)
            try:
                st = os.lstat(p)
            except OSError:
                continue
            kind = "link" if stat.S_ISLNK(st.st_mode) else "dir" if stat.S_ISDIR(st.st_mode) \
                else "file" if stat.S_ISREG(st.st_mode) else "other"
            out[os.path.relpath(p, root)] = {"type": kind, "size": st.st_size, "mtime_ns": st.st_mtime_ns}
    return out


def config_delta(before, after, session_id=None):
    """Entries that differ. Only an entry whose name contains the specialist's own session
    identifier is attributed; everything else, top-level files included, is observed only."""
    own = session_id if isinstance(session_id, str) and SESSION_RE.match(session_id) else None
    out = []
    for name in sorted(set(before) | set(after)):
        if before.get(name) == after.get(name):
            continue
        change = "added" if name not in before else "removed" if name not in after else "changed"
        mine = bool(own and own in name)
        out.append({"name": name, "change": change, "before": before.get(name), "after": after.get(name),
                    "specialist_attributable": mine,
                    "attribution": "own-session-identifier" if mine else "observed/unattributed"})
    return out


# --- worktree preparation -------------------------------------------------

def prepare_worktree(wt):
    """Create <worktree>/.forge as a plain directory, so the sandbox can protect it from the start."""
    fd = os.open(wt, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.close(_pl_dir_at(fd, ".forge"))
    finally:
        os.close(fd)


def private_paths():
    """What specialists may never read: the account's home (Claude login, Git credentials,
    ledger, records), the Claude config directory and the ForgeV2 state directory."""
    home = pwd.getpwuid(os.geteuid()).pw_dir
    paths = [home, claude_config_dir(), state_dir()]
    return sorted({os.path.realpath(p) for p in paths})


def claude_config_dir():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(pwd.getpwuid(os.geteuid()).pw_dir, ".claude")


def require_outside_private(*paths):
    for p in paths:
        for q in private_paths():
            if os.path.commonpath([os.path.realpath(p), q]) == q:
                raise ForgeError(f"{p} is inside {q}, which specialists cannot read; keep projects and "
                                 "worktrees outside the PL's home and state directories")


def validate_project_target(host, root, worktrees):
    """Fail closed on undeclared, remote or overlapping delivery locations.

    ForgeV2's Git/worktree tools currently operate on the LOCAL filesystem.
    A controller elsewhere must not silently use its own checkout when the
    approved development host is elsewhere. Delivery is local: a remote HOST is
    refused.
    """
    if not host or not host.strip() or any(c.isspace() for c in host):
        raise ForgeError("HOST is mandatory: specify the verified development host")
    local = {socket.gethostname().lower(), socket.getfqdn().lower()}
    # IPs are also valid verified HOST values. Compare against addresses
    # actually assigned to a local interface, never DNS resolution alone.
    try:
        r = subprocess.run(["/usr/sbin/ip", "-o", "addr", "show"],
                           capture_output=True, text=True, timeout=5)
        if r.returncode == 0:
            for line in r.stdout.splitlines():
                parts = line.split()
                for i, item in enumerate(parts[:-1]):
                    if item in ("inet", "inet6"):
                        local.add(parts[i + 1].split("/")[0].lower())
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass  # If interfaces cannot be enumerated, numeric targets fail closed.
    if host.lower() not in local:
        raise ForgeError(f"development host {host!r} is not this execution host "
                         f"({socket.gethostname()}); remote execution is not configured; BLOCKED")
    if not root or not worktrees:
        raise ForgeError("ROOT and WORKTREES are both mandatory; no implicit worktree location")
    for label, path in (("ROOT", root), ("WORKTREES", worktrees)):
        if not os.path.isabs(path) or os.path.normpath(path) != path or os.path.realpath(path) != path:
            raise ForgeError(f"{label} must be an absolute, canonical path without symlink aliases: {path!r}")
    # The canonical checkout and the worktree area must be separate siblings
    # below the one explicitly designated project directory.
    if os.path.dirname(root) != os.path.dirname(worktrees) or root == worktrees:
        raise ForgeError("ROOT and WORKTREES must be distinct siblings in one declared project directory")
    project_dir = os.path.dirname(root)
    for protected in PROTECTED_INSTALLS:
        protected = os.path.realpath(protected)
        if any(os.path.commonpath((path, protected)) in (path, protected)
               for path in (project_dir, root, worktrees)):
            raise ForgeError(f"project paths overlap protected Foundry/ForgeV2 installation {protected}")
    require_outside_private(project_dir, root, worktrees)
    return root, worktrees


# --- ledger ---------------------------------------------------------------

def new_ledger(wo, facts, worktree, git_dir, branch, base, base_sha, known_commit, scratch, records):
    return {"wo": wo, "repo": facts["repo"], "root": facts["root"], "worktree": worktree, "git_dir": git_dir,
            "common_dir": facts["common_dir"], "branch": branch, "base": base, "base_sha": base_sha,
            "known_commit": known_commit, "scratch": scratch, "records": records, "limit": LIMIT, "created": now(),
            "counts": {r: 0 for r in ROLES}, "candidate": None, "round": 0, "events": [], "outcome": None}


def _atomic_write(path, text):
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    dfd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)


def _dump(data):
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


@contextmanager
def locked_ledger(path, write=True):
    if write and os.path.lexists(seal_receipt_path(path)):
        raise ForgeError("the delivery record is sealed; the ledger can no longer be changed")
    try:  # a read never creates the lock file or anything else
        lock = os.open(path + ".lock", os.O_RDWR | os.O_CREAT, 0o600) if write \
            else os.open(path + ".lock", os.O_RDONLY)
    except FileNotFoundError:
        lock = os.open(os.path.dirname(path), os.O_RDONLY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            with open(path) as f:
                data = json.load(f)
        except FileNotFoundError:
            raise ForgeError(f"ledger not found: {path}")
        except ValueError as e:
            raise ForgeError(f"ledger {path} is corrupt ({e}); the Work Order cannot continue - "
                             "close it as BLOCKED with a new Work Order id")
        yield data
        if write:
            _atomic_write(path, _dump(data))
    finally:
        os.close(lock)


def write_new_ledger(path, data):
    _private_dir(os.path.dirname(os.path.dirname(path)))
    _private_dir(os.path.dirname(path))
    if os.path.exists(path):
        raise ForgeError(f"ledger already exists: {path}")
    _atomic_write(path, _dump(data))


def pending(d, role=None):
    """Dispatches that have not yet had a result recorded."""
    done = {e["spawn"] for e in d["events"] if e["type"] == "result"}
    return [e for e in d["events"] if e["type"] == "spawn" and e["id"] not in done
            and (role is None or e["role"] == role)]


def worktree_matches_candidate(d):
    head = wgit(d, "rev-parse", "HEAD")
    dirty = wgit(d, "status", "--porcelain", "--", ".", ":!.forge")
    return head == d["candidate"] and not dirty


def spawn(data, role):
    """Count one execution of role. Raises ForgeError if not permitted."""
    if role not in ROLES:
        raise ForgeError(f"unknown role {role}")
    if data["outcome"]:
        raise ForgeError(f"Work Order {data['wo']} is closed ({data['outcome']}); no further dispatch")
    if data["counts"][role] >= LIMIT:
        raise ForgeError(
            f"{role} has used {data['counts'][role]}/{LIMIT} executions for {data['wo']}. "
            "A further execution is prohibited: close the Work Order as ESCALATED with the open findings.")
    if pending(data, role):
        raise ForgeError(f"{role} was already dispatched and has no recorded result; record it first "
                         "(use 'void' if the dispatch produced no result)")
    decision, reason = decide(data)
    if role == "engineer" and decision not in ("BUILD", "CORRECT", "COMMIT"):
        raise ForgeError(f"Engineer dispatch not permitted: next step is {decision} ({reason})")
    if role in REVIEWERS:
        if decision != "REVIEW" or role not in needs_review(data):
            raise ForgeError(f"{role} dispatch not permitted: next step is {decision} ({reason})")
        if not worktree_matches_candidate(data):
            raise ForgeError("worktree does not match the recorded candidate (uncommitted or newer changes); "
                             "commit with forge-commit before review")
    if role == "engineer":
        data["round"] += 1
    data["counts"][role] += 1
    data["events"].append({"t": now(), "type": "spawn", "id": len(data["events"]), "role": role,
                           "n": data["counts"][role], "round": data["round"], "candidate": data["candidate"]})


def record(data, role, outcome, findings=(), note=""):
    if data["outcome"]:
        raise ForgeError(f"Work Order {data['wo']} is closed ({data['outcome']}); results cannot be recorded")
    valid = {"engineer": ("completed", "blocked", "failed", "void")}.get(
        role, ("pass", "findings", "inconclusive", "void"))
    if role not in ROLES or outcome not in valid:
        raise ForgeError(f"{role} outcome must be one of {valid}")
    parsed = []
    for f in findings:
        key, _, sev = f.partition(":")
        sev = sev or "blocking"
        if not SLUG_RE.match(key) or sev not in ("blocking", "advisory", "rejected"):
            raise ForgeError(f"finding must be KEY[:blocking|advisory|rejected], got {f!r}")
        parsed.append({"key": key, "severity": sev})
    if role in REVIEWERS and outcome == "findings" and not parsed:
        raise ForgeError("a findings outcome needs at least one --finding")
    if role in REVIEWERS and outcome == "pass" and any(p["severity"] == "blocking" for p in parsed):
        raise ForgeError("a pass outcome cannot carry blocking findings")
    slots = pending(data, role)
    if not slots:
        raise ForgeError(f"{role} has no dispatch awaiting a result; each result needs its own dispatch")
    slot = slots[-1]
    if role in REVIEWERS and slot["candidate"] != data["candidate"]:
        raise ForgeError("the candidate changed after this reviewer was dispatched; its result is void")
    ran = [e for e in data["events"] if e["type"] == "dispatched" and e["spawn"] == slot["id"]]
    if not ran and outcome != "void":
        raise ForgeError(f"the {role} dispatch has not returned; record 'void' if it was lost")
    reported = ran[-1]["reported"] if ran else None
    if (role, outcome) in (("engineer", "completed"),) + tuple((r, "pass") for r in REVIEWERS) \
            and reported != outcome:
        raise ForgeError(f"the {role} reported {reported or 'no recognisable status line'}, so '{outcome}' "
                         "cannot be recorded for it")
    data["events"].append({"t": now(), "type": "result", "spawn": slot["id"], "role": role, "outcome": outcome,
                           "findings": parsed, "note": note, "round": slot["round"],
                           "candidate": slot["candidate"]})


def _results(d):
    return [e for e in d["events"] if e["type"] == "result" and e["outcome"] != "void"]


def _current_reviews(d):
    return {e["role"]: e for e in _results(d) if e["role"] in REVIEWERS and e["candidate"] == d["candidate"]}


def needs_review(d):
    current = _current_reviews(d)
    return [r for r in REVIEWERS if r not in current or current[r]["outcome"] == "inconclusive"]


def decide(data):
    """Return (decision, reason): BUILD, COMMIT, REVIEW, CORRECT, DELIVER, ESCALATE or BLOCKED."""
    if data["outcome"]:
        return data["outcome"], "Work Order closed"
    events = data["events"]
    results = _results(data)
    eng = [e for e in results if e["role"] == "engineer"]
    if not eng:
        return "BUILD", "dispatch the Engineer"
    if eng[-1]["outcome"] != "completed":
        return "BLOCKED", f"Engineer reported {eng[-1]['outcome']}: {eng[-1]['note']}"
    last_eng = max(i for i, e in enumerate(events) if e["type"] == "result" and e["role"] == "engineer"
                   and e["outcome"] == "completed")
    if any(e["type"] == "no_change" for e in events[last_eng:]):
        return "ESCALATE", "no progress: the Engineer's round produced no change to commit"
    cands = [i for i, e in enumerate(events) if e["type"] == "candidate"]
    if not cands or last_eng > cands[-1]:
        return "COMMIT", "commit the Engineer's work with forge-commit"
    cand = data["candidate"]
    current = _current_reviews(data)
    missing = [r for r in REVIEWERS if r not in current]
    if missing:
        return "REVIEW", f"candidate {str(cand)[:12]} still needs: {', '.join(missing)}"
    blocking = sorted({f["key"] for r in current.values() for f in r["findings"] if f["severity"] == "blocking"})
    inconclusive = [r for r, e in current.items() if e["outcome"] == "inconclusive"]
    if not blocking and not inconclusive:
        return "DELIVER", "Auditor, Tester and DevSecOps PASS on the current candidate"
    # Anti-loop: the same blocking finding surviving a correction means no progress.
    prior = {f["key"] for e in results if e["role"] in REVIEWERS and e["candidate"] != cand
             for f in e["findings"] if f["severity"] == "blocking"}
    repeated = sorted(set(blocking) & prior)
    if repeated:
        return "ESCALATE", f"no progress: blocking finding(s) survived a correction: {', '.join(repeated)}"
    twice = [r for r in REVIEWERS
             if [e["outcome"] for e in results if e["role"] == r][-2:] == ["inconclusive", "inconclusive"]]
    if twice:
        return "ESCALATE", f"INCONCLUSIVE twice in a row from {', '.join(twice)}; resolve the environment"
    # The next step needs the Engineer and all three reviewers (correction) or the inconclusive reviewers.
    if any(data["counts"][r] >= LIMIT for r in (list(ROLES) if blocking else inconclusive)):
        return "ESCALATE", f"execution limit reached with open items: {', '.join(blocking + inconclusive)}"
    if blocking:
        return "CORRECT", f"route to Engineer: {', '.join(blocking)}"
    return "REVIEW", f"re-run after resolving the environment for: {', '.join(inconclusive)}"


# --- dispatch ---------------------------------------------------------------

_REPORTED = {"engineer": re.compile(r"^[\s>*`#]*STATUS\s*:\s*\**\s*(completed|blocked|failed)\b", re.I | re.M)}
for _r in REVIEWERS:
    _REPORTED[_r] = re.compile(r"^[\s>*`#]*VERDICT\s*:\s*\**\s*(PASS|FINDINGS|INCONCLUSIVE)\b", re.I | re.M)


def parse_reported(role, text):
    """The status a specialist reported in its own final message, or None if absent or ambiguous."""
    got = {m.lower() for m in _REPORTED[role].findall(text or "")}
    return got.pop() if len(got) == 1 else None


def _sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_role(role, roles_dir=None):
    """Role prompt and tool list from plugin/roles/<role>.md."""
    path = os.path.join(roles_dir or os.path.join(PLUGIN_ROOT, "roles"), f"{role}.md")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    tools = re.search(r"^tools:\s*(.+)$", m.group(1), re.M) if m else None
    if not tools:
        raise ForgeError(f"{path} has no front matter with a tools: line")
    names = [t.strip() for t in tools.group(1).split(",")]
    if not names or not set(names) <= SPECIALIST_TOOLS:
        raise ForgeError(f"{path} lists tools outside {sorted(SPECIALIST_TOOLS)}")
    return names, m.group(2).strip()


def check_runtime():
    """The sandbox needs bubblewrap and socat; Claude must be the root-owned system binary."""
    for dep in SANDBOX_DEPS:
        if not os.access(dep, os.X_OK):
            raise ForgeError(f"{dep} is missing: specialists run only inside the sandbox (INSTALL.md)")
    exe = os.environ.get("FORGE_CLAUDE")
    if exe:
        return exe
    for q in (CLAUDE, os.path.dirname(CLAUDE)):
        st = os.lstat(q)
        if stat.S_ISLNK(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
            raise ForgeError(f"{q} must be root-owned and not group/world-writable")
    return CLAUDE


def sandbox_settings(role, tools, worktree, scratch, home, private, git_dirs):
    """Claude settings for one specialist run. The Engineer may write the worktree (never .git or
    .forge) and scratch; reviewers only scratch. Commands run in bubblewrap with no network, a
    private /proc and no fallback to running unsandboxed; file tools follow the same paths.
    Git directories are denied explicitly: Claude's sandbox otherwise allows writing the Git
    directory of a repository it starts in (specialists start in scratch, not in the worktree)."""
    writable = ([worktree] if role == "engineer" else []) + [scratch]
    allow = [t for t in tools if t in ("Bash", "Read", "Grep", "Glob")]
    if {"Edit", "Write"} & set(tools):
        allow += [f"Edit(/{p}/**)" for p in writable]
    protected = [os.path.join(worktree, ".git"), os.path.join(worktree, ".forge")] + list(git_dirs)
    deny = [f"Read(/{p}/**)" for p in private] + [f"Edit(/{p})" for p in protected] + \
        [f"Edit(/{p}/**)" for p in protected]
    return {
        "disableAllHooks": True,
        "permissions": {"allow": allow, "deny": deny},
        "sandbox": {
            "enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False,
            "autoAllowBashIfSandboxed": True, "excludedCommands": [], "enableWeakerNestedSandbox": False,
            "allowNestedUserNamespaces": False,
            "filesystem": {"allowWrite": writable + [home], "denyWrite": protected, "denyRead": list(private)},
            "network": {"allowedDomains": [], "strictAllowlist": True},
        },
    }


def role_scratch(d, role):
    """The directory one role starts in and is told to use: its own, inside the Work Order's
    scratch area. Reviewers run at the same time; in one shared directory they overwrote each
    other's files. This is a separation by default location only: the sandbox still lets every
    specialist write anywhere in the scratch area (sandbox_settings)."""
    return os.path.join(d["scratch"], role)


def open_role_scratch(d, role):
    """Open the role's directory for a specialist to start in, and return the descriptor. It is
    made if missing (a Work Order started by an older engine). Anything that is not a real
    directory is refused: every specialist can write in the scratch area and could leave a link
    there for another to start in. The caller starts the process in the opened directory itself
    (`/proc/self/fd/<n>`), not in the path, so that a swap after this check changes nothing."""
    own = role_scratch(d, role)
    try:
        os.mkdir(own, 0o700)
    except FileExistsError:
        pass
    try:
        return os.open(own, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        raise ForgeError(f"{own} is not a directory; no specialist starts there")


def specialist_command(d, role, home, exe=CLAUDE):
    """The fixed command line, environment and working directory (the role's own directory in
    the scratch area) for one specialist run in a fresh HOME. Returns (argv, env, cwd)."""
    tools, body = load_role(role)
    wt, scratch, own = d["worktree"], d["scratch"], role_scratch(d, role)
    private = private_paths()
    require_outside_private(wt, scratch, home)
    system = (f"{body}\n\nForgeV2 assignment: role {role}; worktree {wt}; scratch directory {own} "
              "(your starting directory; use `git -C <worktree>` and absolute paths for the worktree). "
              "You run in a sandbox: Git metadata, the delivery record, the PL's files and the network "
              "are not available to you" + ("" if role == "engineer" else ", and the worktree is read-only") + ".")
    settings = sandbox_settings(role, tools, wt, scratch, home, private, (d["git_dir"], d["common_dir"]))
    argv = [exe, "-p", "--output-format", "json", "--no-session-persistence", "--safe-mode",
            "--setting-sources", "", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
            "--disable-slash-commands", "--tools", ",".join(tools), "--permission-mode", "dontAsk",
            "--settings", json.dumps(settings), "--append-system-prompt", system]
    user = pwd.getpwuid(os.geteuid()).pw_name
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home, "TMPDIR": os.path.join(home, "tmp"),
           "USER": user, "LOGNAME": user, "SHELL": "/bin/bash", "LANG": "C.UTF-8",
           "CLAUDE_CONFIG_DIR": claude_config_dir(), "DISABLE_AUTOUPDATER": "1",
           "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", "FORGE_ROLE": role}
    return argv, env, own


# --- gitleaks ---------------------------------------------------------------

def gitleaks_bin():
    allowed = dict(GITLEAKS_SHA256)
    for h in filter(None, os.environ.get("FORGE_GITLEAKS_SHA256", "").split(",")):
        allowed[h.strip().lower()] = "operator-approved"
    for p in GITLEAKS_PATHS:
        if not os.path.isfile(p):
            continue
        for q in (p, os.path.dirname(p)):
            st = os.stat(q)
            if st.st_uid != 0 or st.st_mode & 0o022:
                raise ForgeError(f"{q} must be root-owned and not group/world-writable")
        with open(p, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        if digest not in allowed:
            raise ForgeError(f"{p} sha256 {digest} is not an approved gitleaks build")
        return p
    raise ForgeError("gitleaks is not installed at an approved path; refusing to commit or push unscanned changes")


def gitleaks_scan(d, *mode, env=None):
    """Scan with ForgeV2's own configuration. Repository allowlists, .gitleaksignore files and
    inline gitleaks:allow comments are not honoured: the scanned source is an empty directory and
    Git is pointed at the Work Order explicitly."""
    exe = gitleaks_bin()
    with tempfile.TemporaryDirectory(prefix="forgev2-scan-") as empty:
        r = subprocess.run([exe, "git", "--no-banner", "--redact", "--ignore-gitleaks-allow",
                            "--config", os.path.join(LIB, "gitleaks.toml"), "--gitleaks-ignore-path", empty,
                            *mode, empty], capture_output=True, text=True,
                           env=_env(env if env is not None else wt_env(d)), cwd=empty)
    if r.returncode != 0:
        sys.stderr.write(r.stdout + r.stderr)
        return False
    return True


def emit(obj):
    json.dump(obj, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
