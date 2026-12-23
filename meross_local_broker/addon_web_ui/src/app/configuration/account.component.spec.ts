import { NO_ERRORS_SCHEMA } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ReactiveFormsModule } from '@angular/forms';
import { of } from 'rxjs';
import { MatSnackBar } from '@angular/material/snack-bar';
import { MatDialog } from '@angular/material/dialog';

import { AdminService } from '@app/services/admin';
import { AccountComponent } from './account.component';

describe('AccountComponent', () => {
  let component: AccountComponent;
  let fixture: ComponentFixture<AccountComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [AccountComponent],
      imports: [ReactiveFormsModule],
      providers: [
        {
          provide: AdminService,
          useValue: {
            getConfiguration: () => of(null),
            updateConfiguration: () => of(null),
            rotateAgentSecret: () => of(true),
            revokeAllSessions: () => of(2),
          },
        },
        { provide: MatSnackBar, useValue: { open: jasmine.createSpy('open') } },
        { provide: MatDialog, useValue: { open: jasmine.createSpy('open') } },
      ],
      schemas: [NO_ERRORS_SCHEMA],
    }).compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(AccountComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('shows the Local Agent maintenance card only when requested', () => {
    expect(fixture.nativeElement.textContent).not.toContain('Rotate Local Agent secret');

    const visibleFixture = TestBed.createComponent(AccountComponent);
    visibleFixture.componentInstance.showAgentMaintenance = true;
    visibleFixture.detectChanges();
    expect(visibleFixture.nativeElement.textContent).toContain('Rotate Local Agent secret');
  });

  it('requires confirmation before rotating the agent secret', () => {
    const admin = TestBed.inject(AdminService) as any;
    const rotate = spyOn(admin, 'rotateAgentSecret').and.returnValue(of(true));
    const confirm = spyOn(window, 'confirm').and.returnValue(false);

    component.rotateAgentSecret();
    expect(rotate).not.toHaveBeenCalled();

    confirm.and.returnValue(true);
    component.rotateAgentSecret();
    expect(rotate).toHaveBeenCalled();
    expect(component.rotatingAgentSecret).toBeFalse();
  });

  it('shows the HTTP sessions card only when maintenance is requested', () => {
    expect(fixture.nativeElement.textContent).not.toContain('Revoke all sessions');

    const visibleFixture = TestBed.createComponent(AccountComponent);
    visibleFixture.componentInstance.showAgentMaintenance = true;
    visibleFixture.detectChanges();
    expect(visibleFixture.nativeElement.textContent).toContain('Revoke all sessions');
  });

  it('revokes sessions only after dialog confirmation and reports the count', () => {
    const admin = TestBed.inject(AdminService) as any;
    const dialog = TestBed.inject(MatDialog) as any;
    const snack = TestBed.inject(MatSnackBar) as any;
    const revoke = spyOn(admin, 'revokeAllSessions').and.returnValue(of(3));
    const open = dialog.open as jasmine.Spy;

    // Cancel: the service is never called.
    open.and.returnValue({ afterClosed: () => of(false) });
    component.revokeAllSessions();
    expect(revoke).not.toHaveBeenCalled();

    // Confirm: the service is called and the snackbar reports the revoked count.
    open.and.returnValue({ afterClosed: () => of(true) });
    component.revokeAllSessions();
    expect(revoke).toHaveBeenCalled();
    expect(component.revokingSessions).toBeFalse();
    expect(snack.open).toHaveBeenCalledWith('All session tokens revoked (3).', 'Dismiss', { duration: 5000 });
  });

  it('shows no success snackbar when the revocation fails', () => {
    const admin = TestBed.inject(AdminService) as any;
    const dialog = TestBed.inject(MatDialog) as any;
    const snack = TestBed.inject(MatSnackBar) as any;
    spyOn(admin, 'revokeAllSessions').and.returnValue(of(null));
    (dialog.open as jasmine.Spy).and.returnValue({ afterClosed: () => of(true) });
    snack.open.calls.reset();

    component.revokeAllSessions();

    expect(component.revokingSessions).toBeFalse();
    expect(snack.open).not.toHaveBeenCalled();
  });
});
