/**
 * What the agent asks the person to review before it generates (decision 0044): each video's
 * contact sheet, the frames proposed from a track and the tracks, then the cut-outs. In the
 * agent's first build from video (`haas/tm1@v10`, 2026-12-02) the person was asked to review
 * frame picks and was never shown them or the cut-outs (the video plan, tool gaps 1 and 2).
 */

import type { ProposedFrame, ReviewSheet, Source } from '../api/types.gen.ts'
import { viewText } from './views.ts'

export interface ReviewGroup {
  title: string
  sheets: ReviewSheet[]
  /** the frames the agent last proposed from this video, one by one */
  picks: ProposedFrame[]
}

/** The sheets and proposed frames grouped under each video, in the videos' order, then the
 * cut-outs. A video the job no longer lists is grouped under its source id. */
export function reviewGroups(
  sheets: readonly ReviewSheet[],
  videos: readonly Source[],
  picks: readonly ProposedFrame[] = [],
): ReviewGroup[] {
  const groups: ReviewGroup[] = []
  const named = new Map(videos.map((v) => [v.source_id, v.uri.split('/').pop() ?? v.source_id]))
  const ids = [
    ...new Set([...sheets.flatMap((s) => (s.video ? [s.video] : [])), ...picks.map((p) => p.video)]),
  ]
  ids.sort((a, b) => order(a, videos) - order(b, videos))
  for (const id of ids) {
    groups.push({
      title: named.get(id) ?? id,
      sheets: sheets.filter((s) => s.video === id),
      picks: picks.filter((p) => p.video === id),
    })
  }
  const rest = sheets.filter((s) => !s.video)
  if (rest.length > 0) groups.push({ title: 'Cut-outs', sheets: rest, picks: [] })
  return groups
}

/** A proposed frame's heading: its number on the picks sheet and its time. */
export function pickTitle(pick: ProposedFrame): string {
  const [from, to] = pick.window_s
  if (pick.number == null || pick.time_s == null) {
    return `No frame from ${from.toFixed(1)}-${(to ?? from).toFixed(1)} s`
  }
  return `#${pick.number} · ${pick.time_s.toFixed(2)} s`
}

/** How much of the machine the frame holds, from its tracked mask. */
export function pickFit(pick: ProposedFrame): string {
  if (pick.share == null) return pick.reason ?? ''
  const fills = `the machine fills ${Math.round(pick.share * 100)}% of the frame`
  if (pick.whole) return `${fills}, all of it in frame`
  return pick.border == null || pick.border === 0
    ? fills
    : `${fills}; it runs off ${Math.round(pick.border * 100)}% of the frame's edge`
}

/** Whether a photo was taken from the frame, and as which view. */
export function pickTaken(pick: ProposedFrame): string {
  return pick.taken_as ? `Taken as a photo: ${viewText(pick.taken_view ?? null)}` : 'Not taken'
}

function order(id: string, videos: readonly Source[]): number {
  const i = videos.findIndex((v) => v.source_id === id)
  return i === -1 ? videos.length : i
}

/** A file's URL that changes when the file is rewritten, so the browser shows the new one: the
 * agent overwrites its sheets as it works. */
export function versionedUrl(url: string, version: string): string {
  return `${url}?v=${encodeURIComponent(version)}`
}

/** What a sheet shows, in a line, for the person reviewing it. */
export const REVIEW_HINTS: Record<ReviewSheet['kind'], string> = {
  frames: 'Every few frames of the video, with each frame’s time and sharpness.',
  picks: 'The frames the agent proposes to use as photos, one per stretch of the video.',
  track: 'The machine’s outline carried through the video: check it stays on the machine.',
  cutouts: 'Each photo as the 3D generator gets it: check nothing in front is kept and nothing of the machine is lost.',
}
