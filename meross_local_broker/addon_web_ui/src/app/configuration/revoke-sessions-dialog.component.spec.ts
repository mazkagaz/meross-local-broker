// Modified or added for the MRS100 fork of ha-meross-local-broker (2026-12).
// Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
import { NO_ERRORS_SCHEMA } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { MatDialogRef, MAT_DIALOG_DATA } from '@angular/material/dialog';

import { RevokeSessionsDialogComponent } from './revoke-sessions-dialog.component';

describe('RevokeSessionsDialogComponent', () => {
  let component: RevokeSessionsDialogComponent;
  let fixture: ComponentFixture<RevokeSessionsDialogComponent>;
  let dialogRef: { close: jasmine.Spy };

  beforeEach(async () => {
    dialogRef = { close: jasmine.createSpy('close') };
    await TestBed.configureTestingModule({
      declarations: [RevokeSessionsDialogComponent],
      providers: [
        { provide: MatDialogRef, useValue: dialogRef },
        {
          provide: MAT_DIALOG_DATA,
          useValue: { title: 'Revoke all sessions?', message: 'line1\nline2', confirm: 'Revoke' },
        },
      ],
      schemas: [NO_ERRORS_SCHEMA],
    }).compileComponents();
    fixture = TestBed.createComponent(RevokeSessionsDialogComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('renders the title, message and confirm label from the data', () => {
    const text: string = fixture.nativeElement.textContent;
    expect(text).toContain('Revoke all sessions?');
    expect(text).toContain('line1');
    expect(text).toContain('line2');
    expect(text).toContain('Revoke');
    expect(text).toContain('Cancel');
  });

  it('closes with true on confirm and false on cancel', () => {
    component.close(true);
    expect(dialogRef.close).toHaveBeenCalledWith(true);
    component.close(false);
    expect(dialogRef.close).toHaveBeenCalledWith(false);
  });
});
