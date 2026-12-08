import assert from 'node:assert/strict'
import { test } from 'node:test'

import type { ReviewSheet, Source } from '../api/types.gen.ts'
import { reviewGroups, versionedUrl } from './review.ts'

const video = (id: string, name: string): Source =>
  ({ source_id: id, uri: `machines/haas-tm1/inputs/videos/${name}` }) as Source

const sheet = (kind: ReviewSheet['kind'], label: string, video?: string): ReviewSheet => ({
  kind,
  label,
  path: `machines/haas-tm1/runs/r/${label}.png`,
  video: video ?? null,
  made_at: '2026-12-07T10:00:00Z',
})

test('sheets are grouped by video in the job’s order, then the cut-outs', () => {
  const videos = [video('src-video-a', 'a.mp4'), video('src-video-b', 'b.mp4')]
  const groups = reviewGroups(
    [
      sheet('frames', 'b frames', 'src-video-b'),
      sheet('frames', 'a frames', 'src-video-a'),
      sheet('track', 'a track', 'src-video-a'),
      sheet('cutouts', 'cutouts'),
    ],
    videos,
  )
  assert.deepEqual(
    groups.map((g) => [g.title, g.sheets.map((s) => s.label)]),
    [
      ['a.mp4', ['a frames', 'a track']],
      ['b.mp4', ['b frames']],
      ['Cut-outs', ['cutouts']],
    ],
  )
})

test('a sheet of a video no longer listed keeps its source id as its title', () => {
  const groups = reviewGroups([sheet('frames', 'old', 'src-video-gone')], [])
  assert.deepEqual(groups.map((g) => g.title), ['src-video-gone'])
})

test('nothing to review gives no groups', () => {
  assert.deepEqual(reviewGroups([], [video('src-video-a', 'a.mp4')]), [])
})

test('a rewritten sheet gets a new URL', () => {
  const url = '/api/files/machines/m/runs/r/cutouts/sheet.png'
  assert.notEqual(versionedUrl(url, '2026-12-07T10:00:00Z'), versionedUrl(url, '2026-12-07T10:01:00Z'))
  assert.equal(versionedUrl(url, 'a b'), `${url}?v=a%20b`)
})
