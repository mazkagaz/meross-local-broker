import { TestBed } from '@angular/core/testing';
import { HTTP_INTERCEPTORS } from '@angular/common/http';
import { TranslateModule } from '@ngx-translate/core';

import { CoreModule } from './core.module';
import { RequestedWithInterceptor } from './http/requested-with.interceptor';

describe('CoreModule', () => {
  it('registers the XHR marker interceptor', () => {
    TestBed.configureTestingModule({
      imports: [TranslateModule.forRoot(), CoreModule],
    });
    const interceptors = TestBed.inject(HTTP_INTERCEPTORS);
    expect(interceptors.some((item) => item instanceof RequestedWithInterceptor)).toBeTrue();
  });
});
