// Modified or added for the MRS100 fork of ha-meross-local-broker (2026-12).
// Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
import { Component, Inject, ChangeDetectionStrategy } from '@angular/core';
import { MatDialogRef as MatDialogRef, MAT_DIALOG_DATA as MAT_DIALOG_DATA } from '@angular/material/dialog';

export interface RevokeSessionsDialogData {
  title: string;
  message: string;
  confirm?: string;
}

@Component({
  selector: 'app-revoke-sessions-dialog',
  template: `
    <h2 mat-dialog-title>{{ data.title }}</h2>
    <mat-dialog-content>
      <pre class="confirm-message">{{ data.message }}</pre>
    </mat-dialog-content>
    <mat-dialog-actions align="end">
      <button mat-button type="button" (click)="close(false)">Cancel</button>
      <button mat-raised-button color="warn" type="button" (click)="close(true)">
        {{ data.confirm || 'Revoke' }}
      </button>
    </mat-dialog-actions>
  `,
  styles: [
    `
      .confirm-message {
        white-space: pre-wrap;
        word-break: break-word;
        max-height: 45vh;
        overflow: auto;
        font-size: 12px;
        margin: 0;
      }
    `,
  ],
  changeDetection: ChangeDetectionStrategy.Eager,
  standalone: false,
})
export class RevokeSessionsDialogComponent {
  constructor(
    public dialogRef: MatDialogRef<RevokeSessionsDialogComponent, boolean>,
    @Inject(MAT_DIALOG_DATA) public data: RevokeSessionsDialogData
  ) {}

  close(result: boolean): void {
    this.dialogRef.close(result);
  }
}
