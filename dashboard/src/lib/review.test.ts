import assert from 'node:assert/strict'
import { test } from 'node:test'

import type { ProposedFrame, ReviewSheet, Source } from '../api/types.gen.ts'
import { pickFit, pickTaken, pickTitle, reviewGroups, versionedUrl } from './review.ts'
import { viewText } from './views.ts'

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

const pick = (over: Partial<ProposedFrame>): ProposedFrame => ({
  video: 'src-video-a',
  number: 1,
  window_s: [0, 7.5],
  time_s: 1.5,
  share: 0.42,
  border: 0.12,
  whole: false,
  reason: '',
  image: 'machines/haas-tm1/runs/r/frames/src-video-a_picks/pick_1.png',
  made_at: '2026-12-08T10:00:00Z',
  taken_as: null,
  taken_view: null,
  ...over,
})

test('proposed frames join their video’s group, even with no sheet', () => {
  const groups = reviewGroups([], [video('src-video-a', 'a.mp4')], [pick({}), pick({ number: 2 })])
  assert.deepEqual(groups.map((g) => [g.title, g.picks.length, g.sheets.length]), [['a.mp4', 2, 0]])
})

test('a proposed frame says its number, time, fit and whether it was taken', () => {
  assert.equal(pickTitle(pick({})), '#1 · 1.50 s')
  assert.equal(pickFit(pick({})), "the machine fills 42% of the frame; it runs off 12% of the frame's edge")
  assert.equal(pickFit(pick({ whole: true, border: 0 })), 'the machine fills 42% of the frame, all of it in frame')
  assert.equal(pickTaken(pick({})), 'Not taken')
  assert.equal(
    pickTaken(pick({ taken_as: 'src-frame-1', taken_view: 'front_operator_left' })),
    `Taken as a photo: ${viewText('front_operator_left')}`,
  )
})

test('a window that gave no frame says why', () => {
  const none = pick({ number: null, time_s: null, share: null, border: null, image: null, window_s: [5, 10], reason: 'every frame blurred' })
  assert.equal(pickTitle(none), 'No frame from 5.0-10.0 s')
  assert.equal(pickFit(none), 'every frame blurred')
})
