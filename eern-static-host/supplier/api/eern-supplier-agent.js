module.exports = async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type");
  res.setHeader("Cache-Control", "no-store");
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  if (req.method === "OPTIONS") return res.status(204).end();
  if (req.method !== "POST") return res.status(405).json({error:"Method not allowed"});
  const body = req.body && typeof req.body === "object" ? req.body : {};
  const question = typeof body.question === "string" ? body.question.trim() : "";
  if (body.invoice_id !== "INV-2027-0042" || !question || question.length > 300) {
    return res.status(400).json({error:"Only the fixed synthetic invoice ID and one question of at most 300 characters are accepted."});
  }
  return res.status(200).json({
    agent:"eern_supplier_assistant",
    mode:"read_only",
    invoice_id:"INV-2027-0042",
    question,
    statement:"Supplier statement (synthetic): Pioneer Components' invoice INV-2027-0042 includes an INR 8,000 expedited freight surcharge. The available supplier packet includes a carrier surcharge invoice but does not include signed buyer pre-approval, so it cannot establish buyer approval from this packet. A shipment record is marked delivered. This is a published demo statement, not independent verification.",
    evidence:{
      carrier_surcharge_invoice:"present_in_synthetic_supplier_packet",
      signed_buyer_preapproval:"not_present_in_available_packet",
      shipment_record:"marked_delivered"
    },
    recommended_next_step:"Provide signed buyer approval if it exists, otherwise request a corrected invoice without the expedited freight surcharge.",
    independent_verification:false,
    action_performed:false,
    credentials_received:false,
    data_received:["invoice_id","question"]
  });
};