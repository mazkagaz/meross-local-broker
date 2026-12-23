// Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
// Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
import { Component, OnInit, Input, ChangeDetectionStrategy } from '@angular/core';
import { QRCodeElementType, QRCodeErrorCorrectionLevel } from 'angularx-qrcode';
import { AdminService } from '@app/services/admin';
import { User } from '@app/model/user';
import { UntypedFormBuilder } from '@angular/forms';
import { Validators } from '@angular/forms';
import { Output, EventEmitter } from '@angular/core';
import { Configuration } from '@app/model/configuration';
import { MatSnackBar } from '@angular/material/snack-bar';
import { MatDialog } from '@angular/material/dialog';
import { RevokeSessionsDialogComponent } from './revoke-sessions-dialog.component';

@Component({
  selector: 'configuration-account',
  templateUrl: './account.component.html',
  styleUrls: ['./account.component.scss'],
  changeDetection: ChangeDetectionStrategy.Eager,
  standalone: false,
})
export class AccountComponent implements OnInit {
  accountForm = this.fb.group({
    email: ['', Validators.required],
    password: ['', Validators.required],
  });

  @Output() configurationUpdatedEvent = new EventEmitter<string>();

  public hidePassword: boolean = true;
  public processing: boolean = false;

  public elementType: QRCodeElementType = 'img';
  public correctionLevel: QRCodeErrorCorrectionLevel = 'M';
  public encodedAccountLoginData: string = null;
  public reconfigure: boolean = false;

  public configuration: Configuration = null;
  @Input() showAgentMaintenance: boolean = false;
  public rotatingAgentSecret: boolean = false;
  public revokingSessions: boolean = false;

  constructor(
    private fb: UntypedFormBuilder,
    private adminService: AdminService,
    private snackBarService: MatSnackBar,
    private dialog: MatDialog
  ) {}

  private loadConfiguration(conf: Configuration | null) {
    if (!conf) {
      this.configuration = null;
      this.reconfigure = true;
    } else {
      // Fetch configured data
      this.configuration = conf;
      this.accountForm.controls.password.setValue(null);
      this.accountForm.controls.email.setValue(conf.email);
    }
  }

  ngOnInit(): void {
    this.adminService.getConfiguration().subscribe((configuration: Configuration) => {
      this.loadConfiguration(configuration);
    });
  }

  editConfiguration(reconfigure: boolean): void {
    if (reconfigure) {
      this.adminService.getConfiguration().subscribe(
        (configuration: Configuration) => {
          this.loadConfiguration(configuration);
        },
        (error) => {}
      );
    }
    this.reconfigure = reconfigure;
  }

  rotateAgentSecret(): void {
    if (
      !window.confirm(
        'Rotate the Local Agent secret? MQTT Service will restart and all devices will briefly reconnect.'
      )
    ) {
      return;
    }
    this.rotatingAgentSecret = true;
    this.adminService.rotateAgentSecret().subscribe((ok) => {
      this.rotatingAgentSecret = false;
      this.snackBarService.open(ok ? 'Local Agent secret rotated.' : 'Local Agent secret rotation failed.', 'Dismiss', {
        duration: 5000,
      });
    });
  }

  revokeAllSessions(): void {
    const dialogRef = this.dialog.open(RevokeSessionsDialogComponent, {
      width: '440px',
      data: {
        title: 'Revoke all sessions?',
        message:
          'Every HTTP session token of the local account will be revoked.\n\n' +
          '• Home Assistant integration: must re-authenticate\n' +
          '• Meross Local Pairer: must re-authenticate\n' +
          '• MQTT devices and this Web UI: not affected',
        confirm: 'Revoke',
      },
    });

    dialogRef.afterClosed().subscribe((confirmed) => {
      if (!confirmed) {
        return;
      }
      this.revokingSessions = true;
      this.adminService.revokeAllSessions().subscribe((count) => {
        this.revokingSessions = false;
        if (count === null) {
          // Error already surfaced by the service error snackbar.
          return;
        }
        this.snackBarService.open(
          count > 0 ? `All session tokens revoked (${count}).` : 'No active session token to revoke.',
          'Dismiss',
          { duration: 5000 }
        );
      });
    });
  }

  onSubmit(): void {
    this.processing = true;
    this.adminService
      .updateConfiguration(this.accountForm.controls.email.value, this.accountForm.controls.password.value)
      .subscribe((configuration: Configuration) => {
        if (configuration != null) {
          this.loadConfiguration(configuration);
          this.editConfiguration(false);
          this.configurationUpdatedEvent.emit('ACCOUNT_CONFIGURED');
        }
        this.processing = false;
      });
  }
}
