from django.test import TestCase

from experience.models import Experience


class ExperienceOrderingTests(TestCase):
    """A ordem na tela é a ordem de interesse, não a cronológica."""

    def test_higher_priority_comes_first(self):
        modal = Experience.objects.create(profissional_exp='Experiência secundária', priority=5)
        destaque = Experience.objects.create(profissional_exp='Experiência principal', priority=50)
        self.assertEqual(list(Experience.objects.all()), [destaque, modal])

    def test_same_priority_keeps_insertion_order(self):
        primeira = Experience.objects.create(profissional_exp='Primeira cadastrada')
        segunda = Experience.objects.create(profissional_exp='Segunda cadastrada')
        self.assertEqual(list(Experience.objects.all()), [primeira, segunda])
