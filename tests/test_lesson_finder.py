"""Requests that once got the wrong lessons, or none (docs/REVIEW_QUEUE.md, R19 and R21)."""
import pathlib, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'harness'), str(ROOT / 'tools')]
import context
import gdk

ASKS = {  # request: (first skill, others that must be shown, role)
    'fix clipping skirt on the archer': ('clothing', ['skin-weights', 'cloth-and-hair-secondary-motion'], 'technical-art'),
    'make a sweatshirt': ('clothing', ['skin-weights'], 'technical-art'),
    'her shirt puffs up like a balloon': ('clothing', ['skin-weights'], 'technical-art'),
    'make the cape sway in the wind': ('cloth-and-hair-secondary-motion', ['cloth'], 'animation'),
    'fix the glove wrist': ('anatomical-proportions', ['twist-volume-preservation', 'clothing'], 'technical-art'),
    'Fix clipping': ('attack-obeys-the-body', ['clothing', 'skin-weights'], 'animation'),
    'Stop the boots going through the floor': ('contact-detection', ['fk-and-ik'], 'animation'),
    'the tail clips through the leg': ('attack-obeys-the-body', ['skin-weights'], 'animation'),
    'Give the jump real weight on landing': ('cinematic-stunts', ['recovery'], 'animation'),
    'his leap looks floaty': ('cinematic-stunts', ['recovery'], 'animation'),
    'draw the bow with a correct hand grip': ('grasp', ['hinges-and-grips', 'object-manipulation'], 'animation'),
}
OTHER = ['clear coat car paint', 'hand painted texture', 'tyre grip on a wet road', 'hand-drawn icons', 'hold a hand of cards',
         'cloth rustle sound', 'dress the level with props', 'footsteps sound the same', 'save system', 'swing the sword',
         'the audio is clipping', 'camera clipping through walls', 'jump buffering and coyote time', 'bullets go through the wall', 'button text clips through the label',
         'the walk clip repeats', 'jump over the heavy crate in the level list']


class LessonFinder(unittest.TestCase):
    def test_clothes_and_hands_get_their_own_lessons(self):
        known = context.Index().c
        for ask, (first, others, role) in ASKS.items():
            with self.subTest(ask):
                data = {}
                text = context.pack(ask, retrieval=data)
                got = [k.rsplit('/', 1)[1] for k in context.subjects(ask)]
                self.assertEqual(got[0], first)
                self.assertEqual(data['matches'][:len(got)], context.subjects(ask))
                for name in [first, *others]:
                    self.assertIn(name, got)
                    self.assertRegex(text, rf'\b{name}\b')
                self.assertTrue(set(context.subjects(ask)) <= set(known))
                self.assertLess(len(text), 9000)
                self.assertEqual(gdk.route(ask, ['gameplay'])[0], role)
                self.assertIn(role, gdk.ART)

    def test_other_meanings_are_left_alone(self):
        for ask in OTHER:
            with self.subTest(ask):
                self.assertEqual(context.subjects(ask), [])


if __name__ == '__main__':
    unittest.main()
