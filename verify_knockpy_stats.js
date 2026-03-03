// Verify statistics data for knockpy
print('✅ Knockpy data verification:\n');

// Count by scan_mode
print('Total knockpy scans:', db.scans.countDocuments({scan_mode: 'knockpy', status: 'completed'}));
print('Total knockpy results:', db.subdomain_results.countDocuments({scan_mode: 'knockpy'}));
print('Distinct knockpy scan_ids:', db.subdomain_results.distinct('scan_id', {scan_mode: 'knockpy'}).length);

// Count vulnerabilities
const vulnCount = db.subdomain_results.aggregate([
  {$match: {scan_mode: 'knockpy'}},
  {$unwind: {path: '$vulnerabilities', preserveNullAndEmptyArrays: false}},
  {$count: 'total'}
]).toArray();
print('Total knockpy vulnerabilities:', vulnCount.length > 0 ? vulnCount[0].total : 0);

print('\n📋 Sample knockpy result:');
db.subdomain_results.findOne({scan_mode: 'knockpy'}, {subdomain: 1, scan_mode: 1, scan_id: 1, vulnerabilities: 1});
