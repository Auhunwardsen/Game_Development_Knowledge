"""Regression checks for Creator Studio multimodal ingest edge cases."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from tools import gdk_creator


ROOT = Path(__file__).resolve().parents[1]


def moves(preset, bone):
    """The joint turns during the clip, whichever axis it uses and wherever its keys sit."""
    scene = gdk_creator.starter_scene(preset)
    poses = [gdk_creator._sample_project_pose(scene, f)[0][bone] for f in range(0, scene["totalFrames"] + 1, 8)]
    return max(abs(p[c] - poses[0][c]) for p in poses for c in ("rx", "ry", "rz")) > 1


class CreatorIngestEdgeTests(unittest.TestCase):
    def test_fighter_digit_segments_are_bound_to_each_joint_and_move_in_pose(self):
        scene = gdk_creator.scaffold_creator_project("fighter")
        by_bone = {
            obj["bone"]: obj for obj in scene["objects"]
            if obj["name"].startswith("DigitSegment_")
        }
        digit_bones = [
            bone["id"] for bone in scene["bones"]
            if bone["id"].startswith(("thumb_", "index_", "middle_", "ring_", "little_",
                                       "toe_big_", "toe_second_", "toe_middle_", "toe_fourth_", "toe_little_"))
        ]
        self.assertEqual(len(digit_bones), 54)
        self.assertEqual(set(by_bone), set(digit_bones))
        self.assertEqual(len({obj["id"] for obj in by_bone.values()}), 54)
        for bone_id, obj in by_bone.items():
            self.assertEqual(obj["bone"], bone_id)
            self.assertGreater(obj["height"], 0)
            self.assertEqual(obj["prim"], "capsule")
            vertices, _, triangles, _ = gdk_creator.generate_mesh_arrays(obj)
            self.assertGreater(len(vertices), 12, bone_id)
            self.assertGreater(len(triangles), 8, bone_id)
            self.assertTrue(np.isfinite(vertices).all(), bone_id)

        _, pose0 = gdk_creator._sample_project_pose(scene, 0)
        _, pose48 = gdk_creator._sample_project_pose(scene, 48)
        changed = []
        for bone_id, obj in by_bone.items():
            local = gdk_creator._trs_mat4(
                obj["pos"], gdk_creator._euler_yxz_to_quat(*obj["rot"]), obj["scale"]
            )
            center0 = (pose0[bone_id] @ local)[:3, 3]
            center48 = (pose48[bone_id] @ local)[:3, 3]
            if float(((center48 - center0) ** 2).sum()) ** 0.5 > 1e-4:
                changed.append(bone_id)
        self.assertEqual(len(changed), 54, f"digit segment centers did not visibly move: {set(digit_bones)-set(changed)}")

    def test_humanoid_fingers_toes_and_foot_joints_are_hierarchical_and_animated(self):
        bones = gdk_creator.starter_scene("fighter")["bones"]
        by_id = {bone["id"]: bone for bone in bones}
        self.assertEqual(len(by_id), len(bones))
        for side in ("L", "R"):
            self.assertEqual(by_id[f"ball_{side}"]["parent"], f"foot_{side}")
            self.assertEqual(by_id[f"toe_{side}"]["parent"], f"ball_{side}")
            for digit, count in (("thumb", 2), ("index", 3), ("middle", 3), ("ring", 3), ("little", 3)):
                parent = f"hand_{side}"
                for segment in range(1, count + 1):
                    bone_id = f"{digit}_{segment}_{side}"
                    self.assertIn(bone_id, by_id)
                    self.assertEqual(by_id[bone_id]["parent"], parent)
                    self.assertGreater(by_id[bone_id]["len"], 0)
                    parent = bone_id
            for digit, count in (("big", 2), ("second", 3), ("middle", 3), ("fourth", 3), ("little", 2)):
                parent = f"toe_{side}"
                for segment in range(1, count + 1):
                    bone_id = f"toe_{digit}_{segment}_{side}"
                    self.assertEqual(by_id[bone_id]["parent"], parent)
                    self.assertGreater(by_id[bone_id]["len"], 0)
                    parent = bone_id
        for bone in bones:
            parent = bone["parent"]
            self.assertTrue(parent is None or parent in by_id, bone["id"])
            seen = {bone["id"]}
            while parent:
                self.assertNotIn(parent, seen, f"cycle at {bone['id']}")
                seen.add(parent)
                parent = by_id[parent]["parent"]

        clip = gdk_creator.starter_scene("fighter")["keyframes"]
        for side in ("L", "R"):
            self.assertNotEqual(clip["48"][f"index_1_{side}"]["ry"], clip["0"][f"index_1_{side}"]["ry"])  # fingers lie along x and close on y
            self.assertNotEqual(clip["48"][f"thumb_1_{side}"]["ry"], clip["0"][f"thumb_1_{side}"]["ry"])
            self.assertNotEqual(clip["48"][f"foot_{side}"]["rx"], clip["0"][f"foot_{side}"]["rx"])
            self.assertNotEqual(clip["48"][f"toe_big_1_{side}"]["rx"], clip["0"][f"toe_big_1_{side}"]["rx"])
        for digit in ("thumb_1_L", "index_1_L", "toe_big_1_L", "foot_L"):
            self.assertEqual(clip["0"][digit]["rx"], clip["84"][digit]["rx"], f"loop does not close for {digit}")

    def test_creature_archetypes_have_bodyplan_appropriate_distal_joints(self):
        wolf = gdk_creator.starter_scene("wolf")["bones"]
        wolf_ids = {b["id"] for b in wolf}
        for limb in ("hand_L", "hand_R", "foot_L", "foot_R"):
            for digit in range(1, 5):
                for segment in (1, 2):
                    bone_id = f"paw_{digit}_{segment}_{limb}"
                    self.assertIn(bone_id, wolf_ids)
            self.assertTrue(any(b["id"].startswith("paw_") and b["parent"] == limb for b in wolf))
        self.assertTrue(moves("wolf", "paw_1_1_hand_R"), "paw_1_1_hand_R")

        drake = gdk_creator.starter_scene("drake")["bones"]
        drake_ids = {b["id"] for b in drake}
        self.assertTrue({f"talon_{d}_{s}_hand_{side}" for d in range(1,4) for s in range(1,3) for side in ("L","R")}.issubset(drake_ids))
        self.assertTrue(moves("drake", "talon_1_1_hand_L"), "talon_1_1_hand_L")

        digitigrade = gdk_creator.starter_scene("digitigrade_biped")["bones"]
        self.assertTrue(any(b["id"] == "claw_1_1_L" and b["parent"] == "digit_L" for b in digitigrade))
        unguligrade = gdk_creator.starter_scene("unguligrade_biped")["bones"]
        self.assertTrue(any(b["id"] == "hoof_inner_L" and b["parent"] == "hoof_L" for b in unguligrade))

        serpent = gdk_creator.starter_scene("serpentine")["bones"]
        serpent_ids = {b["id"] for b in serpent}
        self.assertIn("seg_10", serpent_ids)  # limbless body plan uses a continuous articulated chain
        self.assertNotIn("hand_L", serpent_ids)
        for segment in range(1, 11):
            bid = f"seg_{segment}"
            self.assertTrue(moves("serpentine", bid), bid)

    def test_all_creature_presets_keep_valid_joint_hierarchies_and_distal_motion(self):
        # Include limbless, quadruped, hybrid, six-legged, mechanical and biped
        # body plans so new presets cannot silently fall outside rig coverage.
        centaur = gdk_creator.starter_scene("centaur")["bones"]
        centaur_by_id = {b["id"]: b for b in centaur}
        self.assertEqual(len(centaur_by_id), len(centaur))
        self.assertEqual(sum(b["id"].startswith(("thumb_", "index_", "middle_", "ring_", "little_")) for b in centaur), 28)
        for side in ("L", "R"):
            for digit, count in (("thumb",2),("index",3),("middle",3),("ring",3),("little",3)):
                parent = f"hand_{side}"
                for segment in range(1, count + 1):
                    bid = f"{digit}_{segment}_{side}"
                    self.assertEqual(centaur_by_id[bid]["parent"], parent)
                    parent = bid
        for leg in ("fl_L", "fl_R", "hl_L", "hl_R"):
            self.assertEqual(centaur_by_id[f"hoof_inner_{leg}"]["parent"], f"hoof_{leg}")
            self.assertEqual(centaur_by_id[f"hoof_outer_{leg}"]["parent"], f"hoof_{leg}")
        self.assertTrue(moves("centaur", "index_1_L"), "index_1_L")

        hexapod = gdk_creator.starter_scene("hexapod")["bones"]
        for side in ("L", "R"):
            for leg in (1,2,3):
                bid = f"tibia_{side}{leg}"
                self.assertIn(bid, {b["id"] for b in hexapod})
                self.assertTrue(moves("hexapod", bid), bid)

        mech = gdk_creator.starter_scene("mech_walker")["bones"]

        all_presets = (
            gdk_creator.starter_scene("fighter")["bones"], gdk_creator.starter_scene("mage")["bones"],
            gdk_creator.starter_scene("wolf")["bones"], gdk_creator.starter_scene("drake")["bones"],
            hexapod, gdk_creator.starter_scene("digitigrade_biped")["bones"],
            gdk_creator.starter_scene("unguligrade_biped")["bones"], gdk_creator.starter_scene("serpentine")["bones"],
            centaur, mech,
        )
        for bones in all_presets:
            ids = [b["id"] for b in bones]
            by_id = {b["id"]: b for b in bones}
            self.assertEqual(len(ids), len(set(ids)), "duplicate bone IDs")
            for bone in bones:
                parent = bone["parent"]
                self.assertTrue(parent is None or parent in by_id, f"orphan {bone['id']}")
                seen = {bone["id"]}
                while parent is not None:
                    self.assertNotIn(parent, seen, f"cycle from {bone['id']}")
                    seen.add(parent)
                    parent = by_id[parent]["parent"]

    def test_starter_feet_stand_still_whatever_the_body_plan(self):
        feet = {"wolf": ["hand_L", "foot_L", "foot_R"], "drake": ["foot_L", "foot_R"], "digitigrade_biped": ["digit_L", "digit_R"],
                "unguligrade_biped": ["hoof_L", "hoof_R"], "centaur": ["hoof_hl_L", "hoof_hl_R"], "mech_walker": ["pad_L", "pad_R"]}
        for preset, ids in feet.items():
            scene = gdk_creator.starter_scene(preset)
            start = gdk_creator._sample_project_pose(scene, 0)[1]
            for frame in range(0, scene["totalFrames"] + 1, 6):
                world = gdk_creator._sample_project_pose(scene, frame)[1]
                for bone in ids:
                    slip = float(np.linalg.norm(world[bone][:3, 3] - start[bone][:3, 3]))
                    self.assertLess(slip, 0.01, f"{preset} {bone} moves at F{frame}")

    def test_human_arms_and_hands_have_human_length(self):
        rest = {b["id"]: b["rest"] for b in gdk_creator.starter_scene("fighter")["bones"]}
        height = 1.81
        self.assertAlmostEqual(rest["forearm_L"][0] / height, 0.186, delta=0.01)
        self.assertAlmostEqual(rest["hand_L"][0] / height, 0.146, delta=0.01)

    def test_portrait_and_landscape_images_use_aspect_preserving_contain(self):
        for dimensions in ((96, 24), (24, 96)):
            img = Image.new("RGBA", dimensions, (0, 0, 0, 0))
            pad_x, pad_y = max(1, dimensions[0]//10), max(1, dimensions[1]//10)
            ImageDraw.Draw(img).rectangle((pad_x, pad_y, dimensions[0]-pad_x-1, dimensions[1]-pad_y-1), fill=(230, 40, 20, 255))
            fitted = gdk_creator.fit_image_to_square(img, 128)
            alpha = fitted.getchannel("A")
            bbox = alpha.getbbox()
            self.assertIsNotNone(bbox)
            width, height = bbox[2]-bbox[0], bbox[3]-bbox[1]
            expected = (dimensions[0]-2*pad_x) / (dimensions[1]-2*pad_y)
            self.assertAlmostEqual(width / height, expected, delta=0.1)
            self.assertEqual(fitted.size, (128, 128))

    def test_video_frames_are_contained_without_aspect_distortion(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wide.png"
            Image.new("RGB", (96, 24), (245, 245, 245)).save(path)
            frame = gdk_creator._load_video_frames_rgba(path)[0]
            mask = (frame[:, :, 0] > 220) & (frame[:, :, 1] > 220) & (frame[:, :, 2] > 220)
            ys, xs = mask.nonzero()
            ratio = (xs.max()-xs.min()+1) / (ys.max()-ys.min()+1)
            self.assertAlmostEqual(ratio, 4.0, delta=0.25)

    def test_black_foreground_is_retained_in_palette(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            img = Image.new("RGBA", (80, 48), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw.rectangle((12, 12, 67, 35), fill=(0, 0, 0, 255))
            draw.rectangle((28, 18, 45, 29), fill=(220, 40, 20, 255))
            path = root / "black_detail.png"
            img.save(path)
            result = gdk_creator.ingest_image_to_asset(path, root / "out", mode="cutout_2d", validate=False)
            self.assertTrue(result["ok"])
            self.assertIn("#000000", result["image_scan"]["dominant_palette"])

    def test_empty_alpha_image_is_rejected_instead_of_becoming_a_solid_sprite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "empty.png"
            Image.new("RGBA", (80, 48), (0, 0, 0, 0)).save(path)
            with self.assertRaisesRegex(ValueError, "no visible foreground"):
                gdk_creator.ingest_image_to_asset(path, root / "out", mode="cutout_2d", validate=False)

    def test_custom_video_decode_failure_does_not_use_demo_motion(self):
        source = (ROOT / "tools" / "gdk_creator.py").read_text(encoding="utf-8")
        start = source.index("function sampleVideoMotionPoseFrame(")
        stop = source.index("function extractVideoMotionToActiveRig(", start)
        sample = source[start:stop]
        self.assertIn("if (customVideoLoaded)", sample)
        self.assertIn("if (videoLoadPending) throw new Error", source)
        self.assertIn("videoLoadError = 'Selected video could not be decoded", source)
        self.assertIn("throw new Error('Video frame is not decoded yet", sample)
        extract = source[stop:source.index("// Savitzky-style Gaussian Temporal Smoothing", stop)]
        self.assertIn("reject(new Error('Timed out waiting for decoded video frame.'" , extract)
        self.assertNotIn("setTimeout(done, 45)", extract)

    def test_high_vertex_mesh_indices_are_not_silently_truncated(self):
        source = (ROOT / "tools" / "gdk_creator.py").read_text(encoding="utf-8")
        self.assertIn("function makeIndexArray(values, vertexCount)", source)
        self.assertIn("new Uint32Array(values)", source)
        self.assertIn("componentType: idx.BYTES_PER_ELEMENT === 4 ? 5125 : 5123", source)
        self.assertNotIn("idxOut.slice(0, 65000)", source)
        self.assertNotIn("Array.from(readAcc(prim.indices)).slice(0, 65000)", source)


if __name__ == "__main__":
    unittest.main()
