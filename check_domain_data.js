// Check subdomain results for ds.study.iitm.ac.in
print('=== SUBDOMAIN RESULTS FOR ds.study.iitm.ac.in ===\n');

var results = db.subdomain_results.find({
    $or: [
        {subdomain: 'ds.study.iitm.ac.in'},
        {domain: 'ds.study.iitm.ac.in'}
    ]
}).toArray();

print(`Total results: ${results.length}\n`);

results.forEach(function(r) {
    print('---');
    print(`Domain: ${r.subdomain || r.domain}`);
    print(`Scan Mode: ${r.scan_mode}`);
    print(`Scan ID: ${r.scan_id}`);
    print(`Has Location: ${!!r.location}`);
    if (r.location) {
        print(`  City: ${r.location.city || 'N/A'}`);
        print(`  Country: ${r.location.country || 'N/A'}`);
    }
    print(`Has TLS: ${!!(r.httpx_tls_issuer_cn || r.tls_issuer)}`);
    if (r.httpx_tls_issuer_cn) {
        print(`  Issuer: ${r.httpx_tls_issuer_cn}`);
    }
    print(`Has Fingerprint: ${!!(r.fingerprint_md5 || r.md5_hash)}`);
    if (r.fingerprint_md5) {
        print(`  MD5: ${r.fingerprint_md5}`);
    }
    print(`Has FFUF: ${!!r.ffuf}`);
    if (r.ffuf) {
        print(`  FFUF results: ${Object.keys(r.ffuf).length}`);
    }
    print(`Has Tech: ${!!(r.httpx_tech || r.technologies)}`);
    print('');
});

// Also check scan metadata
print('\n=== SCAN METADATA ===');
var scan = db.scans.findOne({domain: 'ds.study.iitm.ac.in'});
if (scan) {
    print(`Scan ID: ${scan._id}`);
    print(`Mode: ${scan.scan_mode}`);
    print(`Status: ${scan.status}`);
    print(`Domain: ${scan.domain}`);
}
