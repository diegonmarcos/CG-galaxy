#!/usr/bin/env python3
"""#2501 the world list equals the declarations (a new project appears by itself) and a bundle is deterministic."""
import importlib.util
import json
import os
import shutil
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def module(name, root=None):
    if root:
        os.environ["GALAXY_ROOT"] = root
    else:
        os.environ.pop("GALAXY_ROOT", None)
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), os.path.join(ROOT, "worlds", name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def scratch():
    d = tempfile.mkdtemp()
    shutil.copytree(os.path.join(ROOT, "worlds"), os.path.join(d, "worlds"))
    for p in os.listdir(os.path.join(ROOT, "b_Projects")):
        os.makedirs(os.path.join(d, "b_Projects", p))
        shutil.copy(os.path.join(ROOT, "b_Projects", p, "build.json"), os.path.join(d, "b_Projects", p))
    return d


class Worlds(unittest.TestCase):
    def test_every_declaration_is_a_galaxy(self):
        worlds = module("gen-worlds").generate()["worlds"]
        projects = [p for p in os.listdir(os.path.join(ROOT, "b_Projects")) if os.path.isfile(os.path.join(ROOT, "b_Projects", p, "build.json"))]
        imported = [f[: -len(".build.json")] for f in os.listdir(os.path.join(ROOT, "worlds", "imported"))]
        self.assertEqual(sorted(projects + imported), [w["id"] for w in worlds if w["group"] == "galaxys"])
        self.assertEqual(["floor796", "cyber-city-orion"], [w["id"] for w in worlds if w["group"] == "favs"])

    def test_the_committed_list_is_current(self):
        with open(os.path.join(ROOT, "worlds.json"), encoding="utf-8") as f:
            self.assertEqual(module("gen-worlds").render(), f.read())

    def test_mutant_a_new_project_appears_and_the_committed_list_goes_stale(self):
        d = scratch()
        os.makedirs(os.path.join(d, "b_Projects", "galaxy-new"))
        with open(os.path.join(d, "b_Projects", "galaxy-new", "build.json"), "w") as f:
            json.dump({"name": "Galaxy-New"}, f)
        shutil.copy(os.path.join(ROOT, "worlds.json"), d)
        gen = module("gen-worlds", d)
        new = [w for w in gen.generate()["worlds"] if w["id"] == "galaxy-new"]
        self.assertEqual("Galaxy New", new[0]["name"])
        self.assertTrue(new[0]["bundle"].endswith("/galaxy-new.world.zip"))
        with self.assertRaises(SystemExit):
            gen.main(["--check"])

    def test_mutant_a_third_party_site_is_never_a_bundle(self):
        d = scratch()
        p = os.path.join(d, "worlds", "declare.json")
        with open(p) as f:
            top = json.load(f)
        top["favs"][0]["source"] = "bundle"
        with open(p, "w") as f:
            json.dump(top, f)
        with self.assertRaises(SystemExit):
            module("gen-worlds", d).generate()

    def test_a_bundle_is_the_same_bytes_every_time(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "dist", "_app"))
        for n, text in (("index.html", "<p>x</p>"), ("_app/a.js", "1")):
            with open(os.path.join(d, "dist", n), "w") as f:
                f.write(text)
        b = module("bundle")
        one = b.bundle("w", os.path.join(d, "dist"), os.path.join(d, "a"), "c")[1]
        os.utime(os.path.join(d, "dist", "index.html"), (1, 1))
        self.assertEqual(one, b.bundle("w", os.path.join(d, "dist"), os.path.join(d, "b"), "c")[1])


if __name__ == "__main__":
    unittest.main()
