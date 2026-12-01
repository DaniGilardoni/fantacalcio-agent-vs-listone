import type { Role, Tier } from '../types';

export const ROLES: Role[] = ['P', 'D', 'C', 'A'];
export const TIERS: Tier[] = ['low', 'mid', 'high'];

export const ROLE_NAME: Record<Role, string> = { P: 'Goalkeepers', D: 'Defenders', C: 'Midfielders', A: 'Forwards' };
export const TIER_NAME: Record<Tier, string> = { low: 'cheap', mid: 'mid-price', high: 'expensive' };

export const TERM_NAME: Record<string, string> = {
  fm_prev: 'Fantamedia',
  pv_prev: 'Games played',
  openplay_rate_prev: 'Open-play G+A',
  pen_share_prev: 'Penalties taken',
  gs_rate_prev: 'Goals conceded',
  pen_saved_prev: 'Penalties saved',
};

/** The role badge: the letter always carries the identity, the colour only repeats it. */
export function RoleBadge({ role, size = 'md' }: { role: Role; size?: 'sm' | 'md' | 'lg' }) {
  return (
    <span className={`role role--${role} role--${size}`} title={ROLE_NAME[role]}>
      <span aria-hidden="true">{role}</span>
      <span className="visually-hidden">{ROLE_NAME[role]}</span>
    </span>
  );
}
