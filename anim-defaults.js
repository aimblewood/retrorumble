// Retro Rumble — default move timelines, shared by the game (index.html) and the
// Animation Studio (studio.html).
//
// Timing is in game ticks: the match runs at 42 ticks a second.
// A frame is either a built-in sprite or an imported image:
//   ref: { sheet: 'idle' | 'run' | 'punch', col }   64x64 grid sheets (row picked by facing)
//   ref: { move: 'kickOut' }                         96x96 baked rig frames (player_moves_spritesheet.png)
//   img: 'data:image/png;base64,…', anchor: [x, y]  imported art; anchor = the ground point under the feet
// Optional per-frame fields:
//   hold   ticks to show the frame
//   hit    true on frames where the punch/kick can connect
//   shake  screen-shake amount when the frame starts
//   sfx    'hit' | 'miss' | 'thud' | 'grab' | 'rope' when the frame starts
//   phase  body slam only: 'scoop' | 'lift' | 'hold' | 'drop' (drives where the victim is carried)
//   hitPt  [x, y] fist / boot position (shown in the studio)
// Cells of player_moves_spritesheet.png, in order (written by tools/build_move_frames.py).
window.RR_RIG_FRAMES = ['lie', 'lie2', 'kickout', 'sit', 'kneel', 'hurt', 'stagger', 'flyback', 'falling', 'lockup', 'grab', 'lift',
  'slam', 'bridge', 'lariat', 'guard', 'stompUp', 'stompDown', 'cover', 'dive', 'lieFront', 'crouch', 'flex', 'flex2', 'climb', 'shove',
  'kneeUp', 'kickOut', 'headbutt', 'ropeLean'];

window.RR_ANIM_DEFAULTS = {
  version: 1,
  hz: 42,
  moves: {
    idle: {
      name: 'Idle', loop: true,
      frames: [{ ref: { sheet: 'idle', col: 0 }, hold: 12 }],
    },
    walk: {
      name: 'Walk', loop: true,
      frames: [0, 1, 2, 3, 4, 5, 6, 7, 8].map(col => ({ ref: { sheet: 'idle', col }, hold: 5 })),
    },
    run: {
      name: 'Run', loop: true,
      frames: [0, 1, 2, 3, 4, 5, 6, 7].map(col => ({ ref: { sheet: 'run', col }, hold: 3 })),
    },
    punch: {
      name: 'Punch',
      frames: [
        { ref: { sheet: 'punch', col: 1 }, hold: 2 },
        { ref: { sheet: 'punch', col: 2 }, hold: 2 },
        { ref: { sheet: 'punch', col: 3 }, hold: 2 },
        { ref: { sheet: 'punch', col: 4 }, hold: 2, hit: true },
        { ref: { sheet: 'punch', col: 4 }, hold: 2, hit: true },
        { ref: { sheet: 'punch', col: 4 }, hold: 2, hit: true },
        { ref: { sheet: 'punch', col: 3 }, hold: 2 },
        { ref: { sheet: 'punch', col: 2 }, hold: 2 },
        { ref: { sheet: 'punch', col: 0 }, hold: 2 },
      ],
    },
    kick: {
      name: 'Kick',
      frames: [
        { ref: { move: 'kneeUp' }, hold: 9 },
        { ref: { move: 'kickOut' }, hold: 7, hit: true },
        { ref: { move: 'kickOut' }, hold: 5 },
        { ref: { move: 'kneeUp' }, hold: 9 },
      ],
    },
    tieup: {
      name: 'Tie-up', loop: true,
      frames: [
        { ref: { move: 'lockup' }, hold: 6 },
        { ref: { move: 'lockup' }, hold: 6 },
        { ref: { move: 'grab' }, hold: 6 },
        { ref: { move: 'lockup' }, hold: 6 },
        { ref: { move: 'lockup' }, hold: 6 },
      ],
    },
    slam: {
      name: 'Body slam (attacker)',
      frames: [
        { ref: { move: 'grab' }, hold: 6, phase: 'scoop' },
        { ref: { move: 'lift' }, hold: 6, phase: 'lift' },
        { ref: { move: 'lift' }, hold: 19, phase: 'hold' },
        { ref: { move: 'slam' }, hold: 11, phase: 'drop' },
      ],
    },
  },
};
