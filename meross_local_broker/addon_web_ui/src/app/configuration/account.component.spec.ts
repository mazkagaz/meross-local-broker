import { NO_ERRORS_SCHEMA } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ReactiveFormsModule } from '@angular/forms';
import { of } from 'rxjs';
import { MatSnackBar } from '@angular/material/snack-bar';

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
          },
        },
        { provide: MatSnackBar, useValue: { open: jasmine.createSpy('open') } },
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
});
