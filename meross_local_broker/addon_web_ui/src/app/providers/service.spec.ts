import { TestBed } from '@angular/core/testing';
import { of } from 'rxjs';

import { AdminService } from '@app/services/admin';
import { ServiceStore } from './service';

describe('ServiceStore', () => {
  it('passes redaction and full-log flags to the admin API', () => {
    const admin = {
      listServices: () => of([]),
      getServiceLog: jasmine.createSpy('getServiceLog').and.returnValue(of([])),
    };
    TestBed.configureTestingModule({
      providers: [ServiceStore, { provide: AdminService, useValue: admin }],
    });

    const store = TestBed.inject(ServiceStore);
    store.fetchServiceLogs('Local API', true, true).subscribe();

    expect(admin.getServiceLog).toHaveBeenCalledWith('Local API', true, true);
  });

  it('redacts logs by default', () => {
    const admin = {
      listServices: () => of([]),
      getServiceLog: jasmine.createSpy('getServiceLog').and.returnValue(of([])),
    };
    TestBed.configureTestingModule({
      providers: [ServiceStore, { provide: AdminService, useValue: admin }],
    });

    TestBed.inject(ServiceStore).fetchServiceLogs('Local API').subscribe();

    expect(admin.getServiceLog).toHaveBeenCalledWith('Local API', true, false);
  });
});
