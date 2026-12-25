from __future__ import annotations
import unittest
from cinematic_studio.audio.gemini_tts import _pcm_to_wav
from cinematic_studio.audio.srt import group_srt_cues, parse_srt
from cinematic_studio.audio.timeline import AudioTimelineError, TimedAudioClip, compose_timed_wav, wav_duration_ms

class SrtTimelineTests(unittest.TestCase):
    def test_subtitle_timing_and_long_pause_grouping(self):
        source='1\n00:00:00,000 --> 00:00:05,000\nHalo siswa.\n\n2\n00:00:05,000 --> 00:00:10,000\nKita mulai.\n\n3\n00:00:20,000 --> 00:00:25,000\nSekarang lanjut.'
        cues=parse_srt(source)
        groups=group_srt_cues(cues,8000)
        self.assertEqual(3,len(cues))
        self.assertEqual([0,20000],[g.start_ms for g in groups])
        self.assertEqual('Halo siswa. Kita mulai.',groups[0].text)
    def test_overlap_in_adjacent_subtitle_cues_is_rejected(self):
        cues=parse_srt('1\n00:00:00,000 --> 00:00:03,000\nSatu.\n\n2\n00:00:02,000 --> 00:00:04,000\nDua.')
        with self.assertRaises(ValueError): group_srt_cues(cues)
    def test_timed_wav_composition_preserves_srt_duration(self):
        first=_pcm_to_wav(b'\x00\x00'*24000)
        second=_pcm_to_wav(b'\x01\x00'*24000)
        result=compose_timed_wav([TimedAudioClip(0,first),TimedAudioClip(10000,second)],15000)
        self.assertEqual(15000,round(wav_duration_ms(result)))
    def test_timed_wav_rejects_overlap_and_beyond_end(self):
        clip=_pcm_to_wav(b'\x00\x00'*48000)
        with self.assertRaises(AudioTimelineError): compose_timed_wav([TimedAudioClip(0,clip),TimedAudioClip(500,clip)],3000)
        with self.assertRaises(AudioTimelineError): compose_timed_wav([TimedAudioClip(2500,clip)],3000)

if __name__=='__main__': unittest.main()
