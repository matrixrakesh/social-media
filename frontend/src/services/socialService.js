import { apiClient } from "./apiClient";

export async function getFeed(cursorUrl = null) {
  if (cursorUrl) {
    const { data } = await apiClient.get(cursorUrl);
    return data;
  }
  const { data } = await apiClient.get("/feed/");
  return data;
}

export async function createPost({ body, audience, files = [] }) {
  if (files.length > 0) {
    const fd = new FormData();
    fd.append("body", body || "");
    if (audience) fd.append("audience", audience);
    files.forEach((f) => fd.append("media", f));
    const { data } = await apiClient.post("/posts/", fd);
    return data;
  }
  const { data } = await apiClient.post("/posts/", { body, audience });
  return data;
}

export async function getPost(postId) {
  const { data } = await apiClient.get(`/posts/${postId}/`);
  return data;
}

export async function deletePost(postId) {
  await apiClient.delete(`/posts/${postId}/`);
}

export async function sharePost(postId, caption = "", audience = "friends") {
  const { data } = await apiClient.post(`/posts/${postId}/share/`, { caption, audience });
  return data;
}

export async function setReaction(postId, reactionType = "like") {
  const { data } = await apiClient.put(`/posts/${postId}/reaction/`, { reaction_type: reactionType });
  return data;
}

export async function removeReaction(postId) {
  await apiClient.delete(`/posts/${postId}/reaction/`);
}

export async function getComments(postId) {
  const { data } = await apiClient.get(`/posts/${postId}/comments/`);
  return data;
}

export async function addComment(postId, body, parentId = null) {
  const payload = parentId ? { body, parent_id: parentId } : { body };
  const { data } = await apiClient.post(`/posts/${postId}/comments/`, payload);
  return data;
}

export async function deleteComment(commentId) {
  await apiClient.delete(`/comments/${commentId}/`);
}

export async function getMyProfile() {
  const { data } = await apiClient.get("/profiles/me/");
  return data;
}

export async function updateMyProfile(payload) {
  const hasFiles = payload?.avatar instanceof File || payload?.cover_image instanceof File;
  if (hasFiles) {
    const fd = new FormData();
    if (payload.display_name !== undefined) fd.append("display_name", payload.display_name);
    if (payload.bio !== undefined) fd.append("bio", payload.bio);
    if (payload.location !== undefined) fd.append("location", payload.location);
    if (payload.website !== undefined) fd.append("website", payload.website);
    if (payload.avatar instanceof File) fd.append("avatar", payload.avatar);
    if (payload.cover_image instanceof File) fd.append("cover_image", payload.cover_image);
    const { data } = await apiClient.patch("/profiles/me/", fd);
    return data;
  }
  const { data } = await apiClient.patch("/profiles/me/", payload);
  return data;
}

export async function getMyPrivacy() {
  const { data } = await apiClient.get("/profiles/me/privacy/");
  return data;
}

export async function updateMyPrivacy(payload) {
  const { data } = await apiClient.patch("/profiles/me/privacy/", payload);
  return data;
}

export async function getUserProfile(userId) {
  const { data } = await apiClient.get(`/profiles/${userId}/`);
  return data;
}

export async function getFriends() {
  const { data } = await apiClient.get("/friends/");
  return data;
}

export async function getFriendSuggestions() {
  const { data } = await apiClient.get("/friends/suggestions/");
  return data;
}

export async function getFriendRequests(direction = "received") {
  const { data } = await apiClient.get(`/friend-requests/?direction=${encodeURIComponent(direction)}`);
  return data;
}

export async function sendFriendRequest(receiverId) {
  const { data } = await apiClient.post("/friend-requests/", { receiver_id: receiverId });
  return data;
}

export async function respondFriendRequest(requestId, action) {
  const { data } = await apiClient.post(`/friend-requests/${requestId}/${action}/`);
  return data;
}

export async function removeFriend(userId) {
  await apiClient.delete(`/friends/${userId}/`);
}

export async function blockUser(userId) {
  await apiClient.post(`/users/${userId}/block/`);
}

export async function unblockUser(userId) {
  await apiClient.delete(`/users/${userId}/block/`);
}

export async function getBlockedUsers() {
  const { data } = await apiClient.get("/blocks/");
  return data;
}

export async function getNotifications() {
  const { data } = await apiClient.get("/notifications/");
  return data;
}

export async function markNotificationRead(id) {
  const { data } = await apiClient.post(`/notifications/${id}/read/`);
  return data;
}

export async function markAllNotificationsRead() {
  const { data } = await apiClient.post("/notifications/read-all/");
  return data;
}

export async function getConversations() {
  const { data } = await apiClient.get("/conversations/");
  return data;
}

export async function openConversation(recipientId) {
  const { data } = await apiClient.post("/conversations/", { recipient_id: recipientId });
  return data;
}

export async function getMessages(conversationId) {
  const { data } = await apiClient.get(`/conversations/${conversationId}/messages/`);
  return data;
}

export async function sendMessage(conversationId, body) {
  const { data } = await apiClient.post(`/conversations/${conversationId}/messages/`, { body });
  return data;
}

export async function searchUsers(q) {
  const { data } = await apiClient.get(`/search/users/?q=${encodeURIComponent(q)}`);
  return data;
}

export async function searchPosts(q) {
  const { data } = await apiClient.get(`/search/posts/?q=${encodeURIComponent(q)}`);
  return data;
}
