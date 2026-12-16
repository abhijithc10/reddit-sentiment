CREATE TABLE comments_first_pass AS
SELECT *,
NULL::TEXT     AS llm_category,
NULL::SMALLINT AS llm_confidence
FROM comments_parent_post
WHERE
body ~* '\m(india|indian|indians|desi|subcontinent|hindu|bollywood|tollywood|kollywood|mollywood|south asian|punjabi|punjab|mumbai|bombay|delhi|banglore|bangaluru|modi|bjp|inc|kerala|brown|kolkota|culcutta|bharat|hindustan|indo\-|inr|rupees|rupee|lakh|crore|rbi|nse|bse|sensex|upi|\.in|site\:in|hindi|dravidic|dravida|jain|kashmir|ladakh|masala)\M'
OR post_title ~* '\m(india|indian|indians|desi|subcontinent|hindu|bollywood|tollywood|kollywood|mollywood|south asian|punjabi|punjab|mumbai|bombay|delhi|banglore|bangaluru|modi|bjp|inc|kerala|brown|kolkota|culcutta|bharat|hindustan|indo\-|inr|rupees|rupee|lakh|crore|rbi|nse|bse|sensex|upi|\.in|site\:in|hindi|dravidic|dravida|jain|kashmir|ladakh|masala)\M'
OR post_body ~* '\m(india|indian|indians|desi|subcontinent|hindu|bollywood|tollywood|kollywood|mollywood|south asian|punjabi|punjab|mumbai|bombay|delhi|banglore|bangaluru|modi|bjp|inc|kerala|brown|kolkota|culcutta|bharat|hindustan|indo\-|inr|rupees|rupee|lakh|crore|rbi|nse|bse|sensex|upi|\.in|site\:in|hindi|dravidic|dravida|jain|kashmir|ladakh|masala)\M'
OR parent_chain ~* '\m(india|indian|indians|desi|subcontinent|hindu|bollywood|tollywood|kollywood|mollywood|south asian|punjabi|punjab|mumbai|bombay|delhi|banglore|bangaluru|modi|bjp|inc|kerala|brown|kolkota|culcutta|bharat|hindustan|indo\-|inr|rupees|rupee|lakh|crore|rbi|nse|bse|sensex|upi|\.in|site\:in|hindi|dravidic|dravida|jain|kashmir|ladakh|masala)\M';

ALTER TABLE comments_first_pass ADD PRIMARY KEY(id);
