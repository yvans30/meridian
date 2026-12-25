import { Injectable, signal } from '@angular/core';
import { Key, Lang, hasKey, translate } from './i18n';

const STORAGE_KEY = 'meridian-lang';

export type Notice = { code: string; params: Record<string, string>; message?: string; detail?: string };

@Injectable({ providedIn: 'root' })
export class I18nService {
  readonly lang = signal<Lang>(this.initial());

  constructor() {
    document.documentElement.lang = this.lang();
  }

  t(key: Key, params: Record<string, string | number> = {}): string {
    return translate(this.lang(), key, params);
  }

  // A code the screen does not know yet still shows, in the English sentence the API sent with it.
  notice(kind: 'warning' | 'error', notice: Notice): string {
    const key = `${kind}.${notice.code}`;
    return hasKey(key) ? this.t(key, notice.params) : (notice.message ?? notice.detail ?? notice.code);
  }

  set(lang: Lang): void {
    this.lang.set(lang);
    document.documentElement.lang = lang;
    try {
      localStorage.setItem(STORAGE_KEY, lang);
    } catch {
      // storage blocked: the choice just won't survive a reload
    }
  }

  toggle(): void {
    this.set(this.lang() === 'fr' ? 'en' : 'fr');
  }

  private initial(): Lang {
    try {
      return localStorage.getItem(STORAGE_KEY) === 'en' ? 'en' : 'fr';
    } catch {
      return 'fr';
    }
  }
}
