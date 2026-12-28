"""ENGINE-RELEASE-BLOCKERS-001: sealed records, source-only publication, no bytecode,
shared-configuration measurement (C-measure) and protected Git metadata.

Deterministic fixtures only: throwaway repositories, a fake `claude`, a local bare
repository as the remote. forge-publish is driven in a subprocess with only its
transport function replaced; check_repo still verifies the real GitHub identity.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_forgev2 as T  # noqa: E402

F, Base, PLUGIN, BIN = T.F, T.Base, T.PLUGIN, T.BIN
ENTRYPOINTS = ("forge-commit", "forge-dispatch", "forge-ledger", "forge-push", "forge-start", "forge-publish")
DRIVER = ("import sys, importlib.machinery, importlib.util\n"
          "sys.dont_write_bytecode = True\n"
          "l = importlib.machinery.SourceFileLoader('forge_publish', sys.argv[1])\n"
          "m = importlib.util.module_from_spec(importlib.util.spec_from_loader('forge_publish', l))\n"
          "l.exec_module(m)\n"
          "url = sys.argv[2]\n"
          "m.remote_url = lambda facts: url\n"
          "sys.argv = ['forge-publish'] + sys.argv[3:]\n"
          "try:\n    sys.exit(m.main())\n"
          "except (m.F.ForgeError, OSError, ValueError) as e:\n    print('REFUSED:', e, file=sys.stderr); sys.exit(1)\n")
# The same driver, plus a concurrent change made right after the first plan is built (as a second
# process could do while forge-publish runs). The checks under test are not replaced.
RACE_DRIVER = DRIVER.replace(
    "sys.argv = ['forge-publish']",
    "import os\n"
    "_build, _calls = m.build, []\n"
    "def _racing_build(*a, **k):\n"
    "    out = _build(*a, **k)\n"
    "    _calls.append(1)\n"
    "    if len(_calls) == 1:\n"
    "        exec(os.environ['FORGE_TEST_RACE'])\n"
    "    return out\n"
    "m.build = _racing_build\n"
    "sys.argv = ['forge-publish']")


class Sealed(Base):
    def setUp(self):
        super().setUp()
        self.need_gitleaks()
        self.deliver()
        with open(os.path.join(self.records, "REPORT.md"), "w") as f:
            f.write("# WO-1 - DELIVERED\n")

    def seal(self):
        r = self.ledger_cmd("seal")
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)


class Seal(Sealed):
    def test_seal_in_place_detached_and_read_only(self):
        before = open(self.ledger, "rb").read()
        out = self.seal()
        self.assertEqual(open(self.ledger, "rb").read(), before)  # never rewritten: no self-hash
        self.assertNotIn("records_sha256", T.load(self.ledger))
        sums = os.path.join(self.records, "SHA256SUMS")
        self.assertEqual(hashlib.sha256(open(sums, "rb").read()).hexdigest(), out["records_sha256"])
        self.assertEqual(T.load(F.seal_receipt_path(self.ledger))["records_sha256"], out["records_sha256"])
        files = F.record_files(T.load(self.ledger), self.ledger)
        self.assertNotIn("ledger.json.lock", " ".join(files))
        for p in list(files.values()) + [sums]:
            self.assertEqual(os.stat(p).st_mode & 0o777, 0o400, p)
        self.assertEqual(os.stat(self.records).st_mode & 0o777, 0o500)
        self.assertEqual(os.listdir(os.path.join(self.wt, ".forge")), [])
        snap = {p: os.stat(p).st_mtime_ns for p in files.values()}
        self.assertEqual(self.ledger_cmd("verify-records").returncode, 0)
        self.assertEqual(self.ledger_cmd("status").returncode, 0)
        self.assertEqual(snap, {p: os.stat(p).st_mtime_ns for p in files.values()})  # reads do not write
        for cmd in (("close", "ESCALATED"), ("record", "engineer", "completed")):  # a sealed ledger takes no write
            r = self.ledger_cmd(*cmd)
            self.assertEqual(r.returncode, 1)
            self.assertIn("the delivery record is sealed", r.stderr)
        self.assertEqual(open(self.ledger, "rb").read(), before)

    def test_changed_missing_and_extra_files_detected(self):
        self.seal()
        rep = os.path.join(self.records, "REPORT.md")
        os.chmod(rep, 0o600)
        with open(rep, "a") as f:
            f.write("tampered\n")
        r = self.ledger_cmd("verify-records")
        self.assertEqual(r.returncode, 1)
        self.assertIn("changed REPORT.md", r.stderr)
        os.chmod(self.records, 0o700)
        os.remove(rep)
        self.assertIn("unexpected file", self._extra())
        self.assertIn("missing REPORT.md", self.ledger_cmd("verify-records").stderr)
        self.assertEqual(self.ledger_cmd("seal").returncode, 1)  # never re-sealed
        self.assertEqual(self.ledger_cmd("close", "DELIVERED").returncode, 1)

    def _extra(self):
        p = os.path.join(self.records, "extra.txt")
        open(p, "w").close()
        err = self.ledger_cmd("verify-records").stderr
        os.remove(p)
        return err

    def test_ledger_change_and_interrupted_seal_detected(self):
        self.seal()
        os.chmod(self.ledger, 0o600)
        d = T.load(self.ledger)
        d["note"] = "x"
        T.save(self.ledger, d)
        self.assertIn("changed ledger.json", self.ledger_cmd("verify-records").stderr)
        os.remove(F.seal_receipt_path(self.ledger))  # as if the seal had stopped before its receipt
        r = self.ledger_cmd("verify-records")
        self.assertEqual(r.returncode, 1)
        self.assertIn("incomplete", r.stderr)

    def test_symlinked_record_refused_and_unclosed_not_sealed(self):
        os.symlink(self.ledger, os.path.join(self.records, "prompts", "l.md"))
        self.assertIn("not a regular file", self.ledger_cmd("seal").stderr)
        d = T.load(self.ledger)
        d["outcome"] = None
        self.assertRaisesRegex(F.ForgeError, "close the Work Order", F.seal_records, d, self.ledger)


class PublishFixture(Sealed):
    def setUp(self):
        super().setUp()
        self.receipt = self.prepare_record()
        self.cand = T.load(self.ledger)["candidate"]
        self.remote = os.path.join(self.tmp, "remote.git")
        self.sh(f"git init -q --bare -b main {self.remote} && git -C {self.root} push -q {self.remote} main")
        self.msg = os.path.join(self.tmp, "msg.txt")
        with open(self.msg, "w") as f:
            f.write("Add feature\n")
        self.penv = {k: v for k, v in self.env.items() if k != "CLAUDE_CODE_SESSION_ID"}

    def prepare_record(self):
        return self.seal()

    def git(self, *a, cwd=None):
        return subprocess.run(["git", *a], cwd=cwd or self.root, env=self.env, capture_output=True,
                              text=True).stdout.strip()

    def diff_hash(self, source):
        r = subprocess.run(["git", "diff", "--full-index", "--binary", self.base, source, "--", ".",
                            ":(exclude).forge"], cwd=self.root, env=self.env, capture_output=True)
        return hashlib.sha256(r.stdout).hexdigest()

    def publish(self, *extra, source=None, **over):
        source, env = source or self.cand, over.pop("env", self.penv)
        driver = over.pop("driver", DRIVER)
        a = {"root": self.root, "repo": T.OWNER_REPO, "base": self.base, "branch": "release/wo-1",
             "author": "Release Bot <release@example.invalid>", "date": "2026-01-01T00:00:00+00:00",
             "ledger": self.ledger, "seal": self.receipt["records_sha256"], "authority": "review-123",
             "tree": f"{source}:{self.msg}", "expect-tree": self.git("rev-parse", f"{source}^{{tree}}"),
             "expect-diff": self.diff_hash(source)}
        commits, mode = over.pop("commits", None), over.pop("approval_mode", 0o600)
        approval = dict(over.pop("approval", {}))
        a.update({k.replace("_", "-"): v for k, v in over.items()})
        argv = [x for k, v in a.items() for x in ("--" + k, v)] + list(extra)
        # the approval transcribes the request, including any further steps given in `extra`
        steps = [{"source": argv[i + 1].split(":")[0]} for i, x in enumerate(argv) if x == "--tree"]
        for key, flag in (("tree", "--expect-tree"), ("diff_sha256", "--expect-diff")):
            for s, v in zip(steps, [argv[i + 1] for i, x in enumerate(argv) if x == flag]):
                s[key] = v
        body = {"authority": a["authority"], "repo": a["repo"], "base": a["base"], "branch": a["branch"],
                "author": a["author"], "date": a["date"], "records_sha256": a["seal"], "steps": steps}
        if commits is not None:
            body["commits"] = commits
        body.update(approval)
        ap = os.path.join(self.tmp, "approval.json")
        if os.path.exists(ap):
            os.remove(ap)
        T.save(ap, body)
        os.chmod(ap, mode)
        argv += ["--approval", ap]
        refs = self.git("for-each-ref"), self.git("for-each-ref", cwd=self.remote)
        r = subprocess.run([sys.executable, "-B", "-c", driver, os.path.join(BIN, "forge-publish"), self.remote,
                            *argv], env=env, capture_output=True, text=True, cwd=self.tmp)
        self.assertEqual(refs[0], self.git("for-each-ref"), "a local ref was written")
        if r.returncode:
            self.assertEqual(refs[1], self.git("for-each-ref", cwd=self.remote), "pushed despite refusal")
            self.assertNotIn("Traceback", r.stderr)
        return r

    def refused(self, text, *extra, **over):
        r = self.publish(*extra, "--push", "--approved-sha", "0" * 40, **over)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(text, r.stderr)

    def amend(self, script):
        """A new source commit on the candidate, re-bound as the ledger candidate is not possible
        (sealed), so these cases use a two-step plan: bad step first, the candidate last."""
        self.sh(f"git checkout -q --detach {self.cand} && {script} && git add -A -f && git commit -qm bad && "
                f"git checkout -q --detach {self.cand}", cwd=self.wt)
        return self.git("rev-parse", "HEAD@{1}", cwd=self.wt)

    def bad_step(self, text, script):
        bad = self.amend(script)
        a = ["--tree", f"{self.cand}:{self.msg}", "--expect-tree", self.git("rev-parse", f"{self.cand}^{{tree}}"),
             "--expect-diff", "0" * 64]
        self.refused(text, *a, source=bad)


class Publish(PublishFixture):
    def test_dry_run_plan_and_push(self):
        r = self.publish()
        self.assertEqual(r.returncode, 0, r.stderr)
        plan = json.loads(r.stdout)
        new = plan["steps"][0]["commit"]
        self.assertFalse(plan["pushed"])
        self.assertEqual(self.git("cat-file", "-t", new), "")  # dry-run objects were disposable
        self.assertEqual(self.git("for-each-ref", cwd=self.remote).count("\n"), 0)
        self.assertEqual(json.loads(self.publish().stdout)["steps"][0]["commit"], new)  # stable SHA
        self.assertEqual(self.publish("--push").returncode, 1)  # no approval of the exact SHA
        self.assertEqual(self.publish("--push", "--approved-sha", new).returncode, 1)  # approval names no commit
        self.assertEqual(self.publish("--push", "--approved-sha", new, commits=[self.cand]).returncode, 1)
        marker = os.path.join(self.tmp, "pre-push-ran")
        hook = os.path.join(self.root, ".git", "hooks", "pre-push")
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, "w") as f:
            f.write(f"#!/bin/sh\ntouch {marker}\nexit 1\n")
        os.chmod(hook, 0o755)
        r = self.publish("--push", "--approved-sha", new, commits=[new])
        self.assertEqual(r.returncode, 1)  # the trusted pre-push hook is not bypassed: its refusal stops the push
        self.assertTrue(os.path.exists(marker))
        with open(hook, "w") as f:
            f.write(f"#!/bin/sh\ntouch {marker}.ok\n")
        r = self.publish("--push", "--approved-sha", new, commits=[new])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(marker + ".ok"))
        self.assertTrue(json.loads(r.stdout)["pushed"])
        self.assertEqual(json.loads(r.stdout)["record"], {"kind": "sealed", "outcome": "DELIVERED",
                                                          "v04_sealed": True})
        self.assertEqual(self.git("rev-parse", "refs/heads/release/wo-1", cwd=self.remote), new)
        raw = self.git("cat-file", "commit", new, cwd=self.remote)
        self.assertIn(f"tree {plan['steps'][0]['tree']}\nparent {self.base}\n"
                      "author Release Bot <release@example.invalid> ", raw)
        self.assertEqual(self.git("rev-list", "--count", new, cwd=self.remote), "2")  # base + one new commit
        self.assertNotIn(self.cand, self.git("rev-list", new, cwd=self.remote))
        self.assertEqual(self.publish("--push", "--approved-sha", new, commits=[new]).returncode, 1)  # no force

    def test_approval_binding_refused_on_any_difference(self):
        for field, value in (("authority", "someone-else"), ("base", "1" * 40), ("branch", "release/other"),
                             ("author", "X <x@example.invalid>"), ("date", "2026-01-02T00:00:00+00:00"),
                             ("records_sha256", "0" * 64), ("repo", "other/repo"), ("extra", "1"),
                             ("commits", ["0" * 40]),
                             ("steps", [{"source": self.cand, "tree": "0" * 40, "diff_sha256": "0" * 64}])):
            r = self.publish(approval={field: value})
            self.assertEqual(r.returncode, 1, field)
            self.assertIn("approval mismatch", r.stderr, field)
        r = self.publish(approval_mode=0o644)
        self.assertEqual(r.returncode, 1)
        self.assertIn("closed to group and others", r.stderr)
        new = json.loads(self.publish().stdout)["steps"][0]["commit"]
        self.assertEqual(json.loads(self.publish(commits=[new]).stdout)["steps"][0]["commit"], new)

    def test_stale_base_refused(self):
        self.sh(f"git clone -q {self.remote} other && cd other && git commit -q --allow-empty -m next && "
                f"git push -q origin main")
        self.refused("stale or unknown base")

    def test_base_not_on_remote_refused(self):
        self.refused("stale or unknown base", base=self.cand)

    def test_tree_mismatch_refused(self):
        self.refused("tree mismatch", expect_tree=self.git("rev-parse", f"{self.base}^{{tree}}"))

    def test_wrong_expect_diff_refused(self):
        self.refused("diff hash mismatch", expect_diff="0" * 64)

    def test_forge_path_refused(self):
        self.bad_step(".forge path", "mkdir -p sub/.forge && echo x > sub/.forge/ledger.json")

    def test_symlink_refused(self):
        self.bad_step("link, submodule or unusual mode", "ln -s calc.py link.py")

    def test_gitleaks_fixture_refused(self):
        bad = self.amend(f"echo 'T = \"{T.token()}\"' > cfg.py")
        self.sh(f"git checkout -q --detach {bad} && git rm -q cfg.py && git commit -qm clean", cwd=self.wt)
        # the secret is in the first published step and removed by the second
        self.refused("final step is not the reviewed candidate", source=bad)
        self.sh(f"git checkout -q --detach {self.cand}", cwd=self.wt)
        a = ["--tree", f"{self.cand}:{self.msg}", "--expect-tree", self.git("rev-parse", f"{self.cand}^{{tree}}"),
             "--expect-diff", hashlib.sha256(subprocess.run(
                 ["git", "diff", "--full-index", "--binary", bad, self.cand], cwd=self.root, env=self.env,
                 capture_output=True).stdout).hexdigest()]
        self.refused("gitleaks", *a, source=bad)

    def test_runtime_identifier_refused_in_line_message_author(self):
        ident = os.path.basename(os.path.dirname(os.path.dirname(self.ledger)))  # synthetic ledger key
        with open(os.path.join(self.tmp, "m2.txt"), "w") as f:
            f.write(f"Change from {self.env['FORGE_STATE_DIR']}\n")
        self.refused("commit message", tree=f"{self.cand}:{self.tmp}/m2.txt")
        self.refused("author or branch", author=f"k{ident} <release@example.invalid>")
        self.bad_step("lines added", f"echo '# built in {self.tmp}' >> calc.py")

    def test_seal_tamper_and_binding_refused(self):
        self.refused("differs from --seal", seal="0" * 64)
        self.refused("PL never publishes", env=self.env)
        self.refused("never the default or a protected branch", branch="main")
        rep = os.path.join(self.records, "REPORT.md")
        os.chmod(rep, 0o600)
        with open(rep, "a") as f:
            f.write("x")
        self.refused("seal mismatch")

    def test_real_identity_check_is_not_loosened(self):
        self.sh(f"git remote set-url origin {self.remote}", cwd=self.root)
        self.refused("repository identity mismatch")

    def test_forge_push_retired_and_guard_denies_publish(self):
        r = self.run_bin("forge-push")
        self.assertEqual(r.returncode, 1)
        self.assertIn("forge-publish", r.stderr)
        self.assertEqual(self.git("for-each-ref", cwd=self.remote).count("\n"), 0)
        self.assertEqual(self.guard("Bash", {"command": "forge-publish --root x"}), "deny")
        self.assertEqual(self.guard("Bash", {"command": "ls"}), "allow")


class PublishRefusals(PublishFixture):
    """One dedicated test per publication refusal. Each reaches its own check (asserted by its
    diagnostic), writes no local ref and pushes nothing, and has a clean positive control."""

    def two_step(self, script):
        """A plan whose first step is a commit made by `script` on the candidate, the candidate last,
        with the correct diff hash for both steps (so only the check under test can refuse it)."""
        first = self.amend(script)
        last = hashlib.sha256(subprocess.run(
            ["git", "diff", "--full-index", "--binary", first, self.cand, "--", ".", ":(exclude).forge"],
            cwd=self.root, env=self.env, capture_output=True).stdout).hexdigest()
        return first, ["--tree", f"{self.cand}:{self.msg}",
                       "--expect-tree", self.git("rev-parse", f"{self.cand}^{{tree}}"), "--expect-diff", last]

    def remote_refs(self):
        return self.git("for-each-ref", cwd=self.remote)

    def test_binary_change_refused(self):
        first, rest = self.two_step("printf 'GIF89a\\000\\001\\002\\377' > blob.bin")
        self.refused("changes a binary file, which cannot be assessed", *rest, source=first)
        first, rest = self.two_step("printf 'text only\\n' > blob.txt")  # positive control
        r = self.publish(*rest, source=first)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(all(s["checks"]["no_binary_change"] for s in json.loads(r.stdout)["steps"]))

    def test_sealed_record_of_another_repository_refused(self):
        self.assertEqual(self.publish().returncode, 0)  # positive control: the record's own repository
        other = os.path.join(self.tmp, "src", "other")
        self.sh(f"git clone -q {self.root} {other} && git -C {other} remote set-url origin "
                "https://github.com/fixture-owner/other.git")
        before = self.remote_refs()
        self.refused("sealed record belongs to a different repository", root=other, repo="fixture-owner/other")
        self.assertEqual(self.remote_refs(), before)

    def test_unassessable_or_identifier_path_refused(self):
        first, rest = self.two_step("echo x > 'q\"uote.py'")  # Git quotes this path in ls-tree
        self.refused("a path cannot be assessed or contains a run-time identifier", *rest, source=first)
        ident = os.path.basename(os.path.dirname(os.path.dirname(self.ledger)))  # synthetic ledger key
        first, rest = self.two_step(f"echo x > k{ident}.py")
        self.refused("a path cannot be assessed or contains a run-time identifier", *rest, source=first)
        first, rest = self.two_step("echo x > plain_name.py")  # positive control
        self.assertEqual(self.publish(*rest, source=first).returncode, 0)

    def test_base_missing_locally_refused(self):
        self.assertEqual(self.publish().returncode, 0)  # positive control
        self.sh(f"git clone -q {self.remote} ahead && cd ahead && git commit -q --allow-empty -m next && "
                "git push -q origin main")
        tip = self.git("rev-parse", "main", cwd=self.remote)
        self.assertEqual(self.git("cat-file", "-t", tip), "")  # the remote tip is unknown to the checkout
        before = self.remote_refs()
        self.refused("the base commit is not present locally", base=tip)
        self.assertEqual(self.remote_refs(), before)

    def approved_push(self, race):
        new = json.loads(self.publish().stdout)["steps"][0]["commit"]
        return self.publish("--push", "--approved-sha", new, commits=[new], driver=RACE_DRIVER,
                            env=dict(self.penv, FORGE_TEST_RACE=race))

    def test_approval_file_changed_during_publication_refused(self):
        ap = os.path.join(self.tmp, "approval.json")
        before = self.remote_refs()
        # same values, different bytes: only the approval file's digest can notice
        r = self.approved_push(f"p = {ap!r}\nb = open(p).read()\nopen(p, 'w').write(b + ' ')\n")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("the approval file changed during publication; nothing was pushed", r.stderr)
        self.assertEqual(self.remote_refs(), before)
        r = self.approved_push(f"p = {ap!r}\nb = open(p).read()\nopen(p, 'w').write(b)\n")  # positive control
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(json.loads(r.stdout)["pushed"])

    def test_plan_changed_during_publication_refused(self):
        before = self.remote_refs()
        # the second, repeated plan differs from the approved one (its commit message changed meanwhile)
        r = self.approved_push(f"open({self.msg!r}, 'w').write('Add feature, revised\\n')\n")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("the plan or the remote changed during publication; nothing was pushed", r.stderr)
        self.assertEqual(self.remote_refs(), before)
        with open(self.msg, "w") as f:
            f.write("Add feature\n")
        r = self.approved_push(f"open({self.msg!r}, 'w').write('Add feature\\n')\n")  # positive control
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.git("rev-parse", "refs/heads/release/wo-1", cwd=self.remote),
                         json.loads(r.stdout)["steps"][0]["commit"])


class Bootstrap(PublishFixture):
    """A record closed without a v0.4 seal (as the v0.3.0 engine leaves it): detached receipt, dry run only."""
    outcome = "DELIVERED"

    def prepare_record(self):
        self.out = os.path.join(self.tmp, "restricted", "bootstrap-receipt.json")
        os.makedirs(os.path.dirname(self.out), mode=0o700)
        files = F.record_files(T.load(self.ledger), self.ledger)
        self.state = lambda: {p: (os.stat(p).st_mode, os.stat(p).st_mtime_ns, open(p, "rb").read())
                              for p in files.values()}
        self.listing = lambda: sorted(os.path.join(b, n) for b, ds, ns in os.walk(self.env["FORGE_STATE_DIR"])
                                      for n in ds + ns)
        self.before = self.state(), self.listing()
        r = self.ledger_cmd("bootstrap-receipt", "--out", self.out)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def boot(self, *extra, **over):
        return self.publish("--bootstrap-receipt", self.out, *extra, **over)

    def test_receipt_is_detached_and_history_is_not_rewritten(self):
        self.assertEqual((self.state(), self.listing()), self.before)  # nothing rewritten, re-moded or added
        self.assertFalse(os.path.exists(os.path.join(self.records, "SHA256SUMS")))
        self.assertFalse(os.path.exists(F.seal_receipt_path(self.ledger)))
        body = T.load(self.out)
        self.assertEqual((body["kind"], body["outcome"], os.stat(self.out).st_mode & 0o777),
                         ("bootstrap-unsealed-record", "DELIVERED", 0o400))
        self.assertEqual(self.ledger_cmd("verify-records").returncode, 1)  # not a v0.4 seal
        self.assertEqual(self.ledger_cmd("bootstrap-receipt", "--out", self.out).returncode, 1)  # no overwrite
        for inside in (os.path.join(self.records, "r.json"), os.path.join(self.root, "r.json"),
                       os.path.join(os.path.dirname(self.ledger), "r.json")):
            r = self.ledger_cmd("bootstrap-receipt", "--out", inside)
            self.assertEqual(r.returncode, 1)
            self.assertIn("outside the record", r.stderr)
        self.assertEqual(self.publish().returncode, 1)  # without the receipt an unsealed record never publishes
        self.assertEqual((self.state(), self.listing()), self.before)

    def test_two_step_dry_run_as_r3_and_never_pushed(self):
        mid = self.amend("echo '# first step' > mid.py")
        d2 = hashlib.sha256(subprocess.run(
            ["git", "diff", "--full-index", "--binary", mid, self.cand, "--", ".", ":(exclude).forge"],
            cwd=self.root, env=self.env, capture_output=True).stdout).hexdigest()
        two = ["--tree", f"{self.cand}:{self.msg}", "--expect-tree", self.git("rev-parse", f"{self.cand}^{{tree}}"),
               "--expect-diff", d2]
        r = self.boot(*two, source=mid)
        self.assertEqual(r.returncode, 0, r.stderr)
        plan = json.loads(r.stdout)
        s1, s2 = plan["steps"]
        self.assertEqual((s1["parent"], s2["parent"], s2["diff_sha256"]), (self.base, s1["commit"], d2))
        self.assertEqual(s2["tree"], self.git("rev-parse", f"{self.cand}^{{tree}}"))
        self.assertEqual(plan["record"], {"kind": "bootstrap-unsealed-record", "outcome": "DELIVERED",
                                          "v04_sealed": False, "publishable": False})
        self.assertFalse(plan["pushed"])
        self.assertEqual(self.git("cat-file", "-t", s2["commit"]), "")  # disposable objects only
        r = self.boot(*two, "--push", "--approved-sha", s1["commit"], "--approved-sha", s2["commit"], source=mid,
                      commits=[s1["commit"], s2["commit"]])
        self.assertEqual(r.returncode, 1)
        self.assertIn("dry run only", r.stderr)
        self.assertEqual(self.git("for-each-ref", cwd=self.remote).count("\n"), 0)
        self.assertEqual((self.state(), self.listing()), self.before)

    def test_record_or_receipt_change_refused(self):
        self.refused("dry run only", "--bootstrap-receipt", self.out)
        r = self.boot(seal="0" * 64)
        self.assertIn("differs from --seal", r.stderr)
        os.chmod(self.out, 0o644)
        self.assertIn("closed to group and others", self.boot().stderr)
        os.chmod(self.out, 0o400)
        with open(os.path.join(self.records, "REPORT.md"), "a") as f:
            f.write("later edit\n")
        r = self.boot()
        self.assertEqual(r.returncode, 1)
        self.assertIn("record changed after the receipt", r.stderr)

    def test_sealed_record_gets_no_bootstrap_receipt(self):
        self.seal()
        r = self.ledger_cmd("bootstrap-receipt", "--out", os.path.join(self.tmp, "restricted", "second.json"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("use its seal", r.stderr)


class BootstrapNotDelivered(Base):
    def test_blocked_record_is_reported_as_it_is(self):
        self.need_gitleaks()
        self.started()
        self.build()
        self.assertEqual(self.ledger_cmd("bootstrap-receipt", "--out", self.tmp + "/open.json").returncode, 1)
        self.assertEqual(self.ledger_cmd("close", "BLOCKED").returncode, 0)
        before = open(self.ledger, "rb").read()
        r = self.ledger_cmd("bootstrap-receipt", "--out", os.path.join(self.tmp, "b.json"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["outcome"], "BLOCKED")  # never turned into DELIVERED
        self.assertEqual(open(self.ledger, "rb").read(), before)
        self.assertEqual(T.load(self.ledger)["outcome"], "BLOCKED")


class FreshEngine(Base):
    """A fresh plugin copy the test process never imports, in its own Git checkout, run with env -i."""

    def setUp(self):
        super().setUp()
        self.need_gitleaks()
        self.engine = os.path.join(self.tmp, "engine")
        self.copy = os.path.join(self.engine, "plugin")
        shutil.copytree(PLUGIN, self.copy, ignore=shutil.ignore_patterns("__pycache__"))
        self.sh("git init -q -b main . && git add -A && git commit -qm engine", cwd=self.engine)
        os.makedirs(os.path.join(self.tmp, "cfg"))
        keep = ("HOME", "FORGE_STATE_DIR", "FORGE_CLAUDE", "FAKE_DIR", "CLAUDE_CODE_SESSION_ID", "FORGE_ALLOW_ROOT",
                "GIT_CONFIG_NOSYSTEM", "GIT_ALLOW_PROTOCOL", "GIT_TERMINAL_PROMPT", "GIT_AUTHOR_NAME",
                "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "TMPDIR", "FORGE_IDENTITY_FILE")
        self.clean = {k: self.env[k] for k in keep if k in self.env}  # no PYTHON* variable at all
        self.clean.update(PATH="/usr/local/bin:/usr/bin:/bin", CLAUDE_CONFIG_DIR=os.path.join(self.tmp, "cfg"))
        self.assertFalse(any(k.startswith("PYTHON") for k in self.clean))

    def run_bin(self, name, *args, cwd=None, env=None):
        return subprocess.run(["/usr/bin/env", "-i", *[f"{k}={v}" for k, v in (env or self.clean).items()],
                               os.path.join(self.copy, "bin", name), *args], cwd=cwd or self.tmp,
                              capture_output=True, text=True)

    def hook(self, command):
        cmd = json.load(open(os.path.join(self.copy, "hooks", "hooks.json")))["hooks"]["PreToolUse"][0]["hooks"][0]
        ev = json.dumps({"session_id": T.SESSION, "tool_name": "Bash", "tool_input": {"command": command},
                         "hook_event_name": "PreToolUse", "cwd": self.root})
        return subprocess.run(["/usr/bin/env", "-i", *[f"{k}={v}" for k, v in self.clean.items()], "/bin/sh", "-c",
                               cmd["command"].replace("${CLAUDE_PLUGIN_ROOT}", self.copy)], input=ev,
                              capture_output=True, text=True)

    def caches(self):
        return [b for b, dirs, _ in os.walk(self.engine) if "__pycache__" in dirs]

    def test_working_modes_write_no_bytecode_and_engine_integrity_matches(self):
        self.deliver()  # forge-start, forge-dispatch x4, forge-ledger record/next/close, forge-commit: all real work
        d = T.load(self.ledger)
        self.assertEqual(len(d["engine_integrity_start"]["head"]), 40)  # a real snapshot of the engine checkout
        self.assertEqual((d["engine_integrity"], d["engine_integrity_keys"], d["outcome"]), ("MATCH", [], "DELIVERED"))
        with open(os.path.join(self.records, "REPORT.md"), "w") as f:
            f.write("# WO-1 - DELIVERED\n")
        seal = json.loads(self.ledger_cmd("seal").stdout)
        self.assertEqual(self.ledger_cmd("verify-records").returncode, 0)
        self.assertEqual(self.ledger_cmd("status").returncode, 0)
        self.assertEqual(self.run_bin("forge-ledger", "integrity", "--path", self.engine).returncode, 0)
        r = self.commit()
        self.assertEqual(r.returncode, 1)
        self.assertIn("sealed", r.stderr)
        r = self.run_bin("forge-push")
        self.assertEqual((r.returncode, "forge-publish" in r.stderr), (1, True))
        ap, msg = os.path.join(self.tmp, "ap.json"), os.path.join(self.tmp, "m.txt")
        with open(msg, "w") as f:
            f.write("Add feature\n")
        a = {"root": self.root, "repo": T.OWNER_REPO, "base": self.base, "branch": "release/x",
             "author": "R <r@example.invalid>", "date": "2026-01-01T00:00:00+00:00", "ledger": self.ledger,
             "seal": seal["records_sha256"], "authority": "review-1", "approval": ap,
             "tree": f"{d['candidate']}:{msg}", "expect-tree": "0" * 40, "expect-diff": "0" * 64}
        T.save(ap, {"authority": "review-1", "repo": a["repo"], "base": a["base"], "branch": a["branch"],
                    "author": a["author"], "date": a["date"], "records_sha256": a["seal"],
                    "steps": [{"source": d["candidate"], "tree": "0" * 40, "diff_sha256": "0" * 64}]})
        os.chmod(ap, 0o600)
        env = {k: v for k, v in self.clean.items() if k != "CLAUDE_CODE_SESSION_ID"}
        r = self.run_bin("forge-publish", *[x for k, v in a.items() for x in ("--" + k, v)], env=env)
        # past argument parsing, seal verification, approval binding and the real identity check; stopped at the
        # transport, which the fixture environment closes (the real remote is never contacted)
        self.assertEqual(r.returncode, 1)
        self.assertIn("cannot read the remote default branch", r.stderr)
        for command, denied in (("ls", False), ("forge-publish --root x", True)):
            r = self.hook(command)
            self.assertIn(r.returncode, (0, 2), r.stderr)
            self.assertEqual(r.returncode == 2 or '"deny"' in r.stdout, denied, r.stdout + r.stderr)
            self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(self.caches(), [])
        self.assertEqual(self.sh("git status --porcelain --ignored", cwd=self.engine).stdout, "")

    def test_engine_change_is_diff_and_never_delivered(self):
        self.started()
        self.build()
        self.assertEqual(self.review()["decision"], "DELIVER")
        os.makedirs(os.path.join(self.copy, "lib", "__pycache__"))  # as a bytecode write into the engine would leave
        r = self.ledger_cmd("close", "DELIVERED")
        self.assertEqual(r.returncode, 1)
        self.assertIn("engine checkout differs", r.stderr)
        self.assertIsNone(T.load(self.ledger)["outcome"])
        r = self.ledger_cmd("close", "ESCALATED")
        self.assertEqual(r.returncode, 0, r.stderr)
        d = T.load(self.ledger)
        self.assertEqual((d["engine_integrity"], d["outcome"]), ("DIFF", "ESCALATED"))
        self.assertIn("pycache", d["engine_integrity_keys"])


class NoBytecode(Base):
    def test_fresh_copy_entrypoints_write_no_bytecode(self):
        copy = os.path.join(self.tmp, "copy", "plugin")
        shutil.copytree(PLUGIN, copy, ignore=shutil.ignore_patterns("__pycache__"))
        env = {"PATH": "/usr/local/bin:/usr/bin:/bin"}
        hook = json.load(open(os.path.join(copy, "hooks", "hooks.json")))["hooks"]["PreToolUse"][0]["hooks"][0]
        cmd = hook["command"].replace("${CLAUDE_PLUGIN_ROOT}", copy)
        ev = json.dumps({"session_id": "none-0000", "tool_name": "Bash", "tool_input": {"command": "ls"}})
        r = subprocess.run(["/usr/bin/env", "-i", "PATH=" + env["PATH"], "HOME=" + self.tmp, "/bin/sh", "-c", cmd],
                           input=ev, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        for name in ENTRYPOINTS:
            r = subprocess.run(["/usr/bin/env", "-i", "PATH=" + env["PATH"], "HOME=" + self.tmp,
                                os.path.join(copy, "bin", name), "--help"], capture_output=True, text=True)
            self.assertNotIn("Traceback", r.stderr, name)
        found = [b for b, dirs, _ in os.walk(os.path.dirname(copy)) if "__pycache__" in dirs]
        self.assertEqual(found, [])

    def test_static_flags(self):
        hooks = open(os.path.join(PLUGIN, "hooks", "hooks.json")).read()
        for line in hooks.splitlines():
            if "python3" in line:
                self.assertIn("/usr/bin/python3 -I -B ", line)
        self.assertIn("python3", hooks)
        for p in [os.path.join(BIN, n) for n in ENTRYPOINTS] + [T.GUARD]:
            src = open(p).read()
            self.assertIn("sys.dont_write_bytecode = True", src, p)
            if "forgelib" in src:
                self.assertLess(src.index("sys.dont_write_bytecode = True"), src.index("sys.path.insert"), p)
                self.assertLess(src.index("sys.dont_write_bytecode = True"), src.index("import forgelib"), p)
        self.assertEqual(sorted(os.listdir(BIN)), sorted(ENTRYPOINTS))
        self.assertEqual(json.load(open(os.path.join(PLUGIN, ".claude-plugin", "plugin.json")))["version"], "0.4.0")


class Measure(Base):
    def test_manifest_is_metadata_only_and_attribution_is_strict(self):
        cfg = os.path.join(self.tmp, "cfg")
        os.makedirs(os.path.join(cfg, "projects", "other-session-1234"))
        with open(os.path.join(cfg, ".credentials.json"), "w") as f:
            f.write("SECRET-CONTENT")
        os.symlink("/etc", os.path.join(cfg, "link"))
        before = F.config_manifest(cfg)
        self.assertEqual(before["link"]["type"], "link")
        self.assertFalse(any(k.startswith("link/") for k in before))
        self.assertEqual(set(before[".credentials.json"]), {"type", "size", "mtime_ns"})
        self.assertNotIn("SECRET-CONTENT", json.dumps(before))
        self.assertNotIn(hashlib.sha256(b"SECRET-CONTENT").hexdigest(), json.dumps(before))
        own = "own-session-abcdef"
        for rel in (".claude.json", "projects/other-session-1234/t.jsonl", f"session-env/{own}"):
            os.makedirs(os.path.dirname(os.path.join(cfg, rel)), exist_ok=True)
            with open(os.path.join(cfg, rel), "w") as f:
                f.write("x")
        delta = {e["name"]: e for e in F.config_delta(before, F.config_manifest(cfg), own)}
        self.assertTrue(delta[f"session-env/{own}"]["specialist_attributable"])
        for rel in (".claude.json", "projects/other-session-1234/t.jsonl"):
            self.assertFalse(delta[rel]["specialist_attributable"])
            self.assertEqual(delta[rel]["attribution"], "observed/unattributed")
        self.assertFalse(any(e["specialist_attributable"] for e in F.config_delta(before, F.config_manifest(cfg))))

    def test_dispatch_records_delta_and_sandbox_invariants_hold(self):
        self.env["CLAUDE_CONFIG_DIR"] = os.path.join(self.tmp, ".claude")
        self.started()
        os.makedirs(os.path.join(self.tmp, ".claude"))
        self.fake_report("engineer", script="touch " + os.path.join(self.tmp, ".claude", "top-level"))
        r = self.dispatch("engineer")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        disp = F.dispatch_dir(self.ledger)
        rec = T.load(os.path.join(disp, os.listdir(disp)[0]))
        self.assertEqual([(e["name"], e["specialist_attributable"]) for e in rec["shared_config_delta"]],
                         [("top-level", False)])
        for role in F.ROLES:
            argv, env, _ = F.specialist_command(T.load(self.ledger), role, os.path.join(self.tmp, "h"))
            s = json.loads(argv[argv.index("--settings") + 1])
            sb = s["sandbox"]
            self.assertTrue(s["disableAllHooks"] and sb["enabled"] and sb["failIfUnavailable"])
            self.assertFalse(sb["allowUnsandboxedCommands"] or sb["enableWeakerNestedSandbox"])
            self.assertEqual(sb["network"], {"allowedDomains": [], "strictAllowlist": True})
            self.assertIn(os.path.realpath(F.claude_config_dir()), sb["filesystem"]["denyRead"])


class GitMetadata(Base):
    def test_optional_locks_off_even_if_caller_asks(self):
        self.assertEqual(F._env()["GIT_OPTIONAL_LOCKS"], "0")
        self.assertEqual(F._env({"GIT_OPTIONAL_LOCKS": "1"})["GIT_OPTIONAL_LOCKS"], "0")
        self.assertEqual(F._env(F.wt_env({"git_dir": "g", "worktree": "w"}))["GIT_OPTIONAL_LOCKS"], "0")

    def integrity(self, *a):
        return self.run_bin("forge-ledger", "integrity", "--path", self.root, *a)

    def test_save_compare_write_nothing_and_detect_changes(self):
        gd = os.path.join(self.root, ".git")
        os.utime(os.path.join(self.root, "calc.py"))  # stat-dirty: a plain status would refresh the index
        state = lambda: (os.stat(gd).st_mtime_ns, F._sha256_file(os.path.join(gd, "index")), sorted(os.listdir(gd)))
        before, snap = state(), os.path.join(self.tmp, "snap.json")
        self.assertEqual(self.integrity("--save", snap).returncode, 0)
        r = self.integrity("--compare", snap)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(state(), before)
        self.assertEqual(self.integrity("--save", os.path.join(self.root, "s.json")).returncode, 1)  # inside
        self.assertEqual(self.integrity("--save", snap).returncode, 1)  # never rebaselined
        os.makedirs(os.path.join(self.root, "pkg", "__pycache__"))
        r = self.integrity("--compare", snap)
        self.assertEqual(r.returncode, 1)
        self.assertIn("pycache", json.loads(r.stdout)["differing"])
        shutil.rmtree(os.path.join(self.root, "pkg"))
        self.sh("git update-ref refs/heads/planted HEAD", cwd=self.root)
        r = self.integrity("--compare", snap)
        self.assertEqual(r.returncode, 1)
        self.assertIn("refs", json.loads(r.stdout)["differing"])
        self.sh("git update-ref -d refs/heads/planted", cwd=self.root)
        os.utime(gd, ns=(1, 1))
        r = self.integrity("--compare", snap)
        self.assertEqual((r.returncode, json.loads(r.stdout)["differing"]), (1, ["git_mtime_ns"]))

    def test_linked_worktree_refused(self):
        self.started()
        r = self.run_bin("forge-ledger", "integrity", "--path", self.wt)
        self.assertEqual(r.returncode, 1)
        self.assertIn("linked worktree", r.stderr)

    def test_engine_that_is_not_a_checkout_is_recorded_unavailable(self):
        self.need_gitleaks()
        self.started()
        d = T.load(self.ledger)
        d["engine_integrity_start"] = {"unavailable": "not a Git checkout"}
        T.save(self.ledger, d)
        self.assertEqual(self.ledger_cmd("close", "BLOCKED").returncode, 0)
        self.assertEqual(T.load(self.ledger)["engine_integrity"], "UNAVAILABLE")  # never reported as MATCH


class Docs(unittest.TestCase):
    def test_docs_state_the_limits(self):
        root = os.path.dirname(PLUGIN)
        ev = open(os.path.join(root, "docs", "evidence", "ENGINE-RELEASE-BLOCKERS-001.md")).read()
        self.assertIn("does not resolve", ev)
        import socket
        for bad in (socket.gethostname(), os.path.expanduser("~") + "/", "/srv/"):
            self.assertNotIn(bad, ev)
        text = open(os.path.join(PLUGIN, "ORCHESTRATOR.md")).read() + \
            open(os.path.join(PLUGIN, "skills", "deliver", "SKILL.md")).read()
        for need in ("--no-optional-locks", "GIT_OPTIONAL_LOCKS=0", "forge-ledger seal", "not enforcement",
                     # the PL launch command itself carries the variable (root-first form, FV2-D026)
                     "FORGE_ALLOW_ROOT=1 DISABLE_AUTOUPDATER=1 GIT_OPTIONAL_LOCKS=0 ", "--bootstrap-receipt", "--approval"):
            self.assertIn(need, text)
        readme = open(os.path.join(PLUGIN, "README.md")).read()
        for stale in ("committed to the branch", "followed by delivery-record files", "`forge-commit`/`forge-push`",
                      "publishes the record |", "describes v0.3.0"):
            self.assertNotIn(stale, readme)  # no v0.3.0 record commit or PL push described as current
        orch = open(os.path.join(PLUGIN, "ORCHESTRATOR.md")).read()
        self.assertNotIn("committed with the", " ".join(orch.split()))  # the ledger is never committed
        flat = " ".join(orch.split())
        for limit in ("procedural, not a security boundary", "operator-transcribed, not authenticated",
                      "no executable `core.fsmonitor`", "shorter than 4 characters", "not atomic"):
            self.assertIn(limit, flat)


if __name__ == "__main__":
    unittest.main()
