import { Component, inject } from '@angular/core';
import { I18nService } from './i18n.service';
import { MatrixService } from './matrix.service';

@Component({
  selector: 'app-warnings',
  template: `
    @if (matrix.matrix()?.warnings; as warnings) {
      @if (warnings.length > 0) {
        <ul data-warnings class="border-b border-line bg-warn-bg px-4 py-2 text-sm text-warn-ink">
          @for (warning of warnings; track $index) {
            <li>{{ i18n.notice('warning', warning) }}</li>
          }
        </ul>
      }
    }
  `,
})
export class Warnings {
  protected readonly matrix = inject(MatrixService);
  protected readonly i18n = inject(I18nService);
}
