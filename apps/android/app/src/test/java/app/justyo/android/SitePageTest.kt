package app.justyo.android

import org.junit.Assert.*
import org.junit.Test

/** A site page that opened Yao goes to the browser at its /p/ address; an invite stays in Yao. */
class SitePageTest {
    @Test fun sitePagesGoUnderP() {
        assertEquals("https://yao.example/p/privacy", sitePageLink("yao.example", "/privacy", null))
        assertEquals("https://yao.example/p/legal#terms", sitePageLink("yao.example", "/legal", "terms"))
        assertEquals("https://yao.example/p/support", sitePageLink("www.yao.example", "/Support/", ""))
        for (page in SITE_PAGES) assertEquals("https://yao.example/p/$page", sitePageLink("Yao.Example", "/$page", null))
    }

    @Test fun invitesAndOthersStay() {
        assertNull(sitePageLink("yao.example", "/Mia", null))
        assertNull(sitePageLink("yao.example", "/", null))
        assertNull(sitePageLink("yao.example", null, null))
        assertNull("already under /p/", sitePageLink("yao.example", "/p/privacy", null))
        assertNull("a service's page", sitePageLink("yao.example", "/services/ifttt", null))
        assertNull(sitePageLink("example.com", "/privacy", null))
        assertNull(sitePageLink(null, "/privacy", null))
    }
}
