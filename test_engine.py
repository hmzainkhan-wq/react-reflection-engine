import json
import unittest
from unittest.mock import patch
from engine import Ollama, SCENARIOS, action, calculate, registry, run, weather


def compare():
    scores = []
    for enabled in (False, True):
        passed = 0
        for fault in SCENARIOS:
            tools = registry()
            tools.tools.pop('weather')
            tools.register('weather', 'Test fixture', {'city':'string'}, lambda city: city+' fixture')
            query, expected = ('Weather in Lahore', 'Lahore fixture') if fault == 'timeout' else ('12 / 3','4.0')
            result = run(query, reflection=enabled, scenario=fault, tools=tools)
            passed += int(result['ok'] and result['answer'] == expected and result['errors'] == 1)
        scores.append(passed)
    return scores


class TestEngine(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(calculate('2^3 + (-4)*2'), 0)
        self.assertEqual(run('What is 18% of 250?')['answer'], '45.0')

    def test_arithmetic_bounds(self):
        for expr in ['2**100', '__import__("os")', 'True', '9'*130, '(-2)**0.5']:
            with self.assertRaises(ValueError):
                calculate(expr)

    def test_real_zero(self):
        self.assertIn('undefined', run('12/0')['answer'])

    def test_comparison(self):
        self.assertEqual(compare(), [0, 5])

    def test_retry_limit(self):
        result = run('test', lambda *args: 'not json')
        self.assertEqual(result['steps'], 3)
        self.assertFalse(result['ok'])

    def test_iteration_limit(self):
        result = run('test', lambda *args: action('calculator', expression='5'))
        self.assertEqual(result['steps'], 6)
        self.assertFalse(result['ok'])

    def test_registry(self):
        tools = registry()
        tools.register('echo', 'Repeat', {'text':'string'}, lambda text: text)
        self.assertEqual(tools.call('echo', {'text':'ok'}), 'ok')

    def test_tool_exception(self):
        tools = registry()
        def broken():
            raise RuntimeError('private')
        tools.register('broken', 'Test', {}, broken)
        result = run('x', lambda *args: action('broken'), tools=tools)
        self.assertNotIn('private', str(result))
        self.assertEqual(result['errors'], 3)

    @patch('engine.fetch')
    def test_weather(self, fetch):
        fetch.side_effect = [{'results':[dict(name='Lahore', latitude=31, longitude=74)]},
                             {'current':dict(temperature_2m=22, relative_humidity_2m=45,
                                             wind_speed_10m=8, time='12:00')}]
        self.assertIn('22 °C', weather('Lahore'))

    @patch('engine.urlopen')
    def test_ollama_protocol(self, http):
        response = http.return_value.__enter__.return_value
        response.read.side_effect = [json.dumps({'message':{'content':s}}).encode() for s in
                                     ['oops', '{"tool":"calculator","args":{"expression":"2+2"}}',
                                      '{"final":"4"}']]
        result = run('2+2', Ollama('fixture-key'))
        self.assertEqual(result['answer'], '4')
        self.assertIn(b'critique', http.call_args_list[1].args[0].data)
        self.assertIn(b'observation', http.call_args_list[2].args[0].data)
        self.assertNotIn('fixture-key', str(result))


if __name__ == '__main__':
    print('Correct outputs out of five (reflection off, on):', compare())
    unittest.main()
